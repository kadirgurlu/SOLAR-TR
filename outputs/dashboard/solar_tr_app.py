"""SOLAR-TR — Streamlit karar destek uygulaması (Aşama 11).
Çalıştırma: python -m streamlit run outputs/dashboard/solar_tr_app.py
"""
from pathlib import Path
import numpy as np
import pandas as pd
import plotly.express as px
import plotly.graph_objects as go

MONTHS = ['Oca','Şub','Mar','Nis','May','Haz','Tem','Ağu','Eyl','Eki','Kas','Ara']
SEASONS = ['Kış','İlkbahar','Yaz','Sonbahar']
SEASON_MAP = {m:s for s, ms in zip(SEASONS,[[12,1,2],[3,4,5],[6,7,8],[9,10,11]]) for m in ms}
SCENARIOS = {'S1':'15°', 'S2':'30° — Referans', 'S3':'45°', 'S4':'Optimum'}
PAGES = ['Genel Bakış','Şehir Analizi','Panel Eğim Optimizasyonu','Hane Enerji Hesaplayıcısı','Kaynak Karşılaştırması','Metodoloji ve Veriler']
SOURCE = 'PVGIS 5.3 / SARAH-3 / ERA5 • 2005–2023 • 5 kWp • Güney • %14 sistem kayıp girdisi'
GREEN='#16796D'; GOLD='#E3A43A'; RED='#BF5549'; BLUE='#306DA4'; DARK='#17324D'


def root_path():
    here = Path(__file__).resolve().parent
    for p in [here, *here.parents]:
        if (p/'data/processed/annual_clean.csv').is_file() and (p/'data/processed/monthly_clean.csv').is_file():
            return p
    raise FileNotFoundError('SOLAR-TR kök klasörü bulunamadı. Dosyayı outputs/dashboard içine yerleştir.')


def load_core(root):
    a = pd.read_csv(root/'data/processed/annual_clean.csv')
    m = pd.read_csv(root/'data/processed/monthly_clean.csv')
    cities = pd.read_csv(root/'data/processed/cities.csv')
    if len(a)!=28 or len(m)!=336 or len(cities)!=7 or a.duplicated(['city','scenario']).any() or m.duplicated(['experiment_id','month']).any():
        raise ValueError('Beklenen 28 yıllık, 336 aylık ve 7 şehir kaydı bulunamadı veya kayıtlar tekrarlı.')
    if not a.groupby('city').scenario.agg(lambda x:set(x)==set(SCENARIOS)).all() or set(a.city)!=set(cities.city) or not cities.city.is_unique:
        raise ValueError('Şehir veya senaryo kapsamı uyuşmuyor.')
    if set(a.experiment_id)!=set(m.experiment_id) or not a.experiment_id.is_unique or not m.groupby('experiment_id').month.agg(lambda x:sorted(x)==list(range(1,13))).all():
        raise ValueError('Aylık deney kapsamı uyuşmuyor.')
    cols=['E_y','H(i)_y','SD_y','peak_power','tilt_angle','latitude','longitude','l_tg','l_aoi','l_spec','l_total']
    if not np.isfinite(a[cols].to_numpy(dtype=float)).all() or not np.isfinite(m[['E_m','SD_m']].to_numpy(dtype=float)).all():
        raise ValueError('Zorunlu sayısal veriler eksik veya geçersiz.')
    if not (a[['E_y','H(i)_y','peak_power']]>0).all().all() or (m[['E_m','SD_m']]<0).any().any() or (a.SD_y<0).any():
        raise ValueError('Enerji veya standart sapma değerleri fiziksel sınır dışında.')
    if not a.peak_power.eq(5).all() or not a.system_loss.eq(14).all() or not a.azimuth.eq(0).all() or not a.year_min.eq(2005).all() or not a.year_max.eq(2023).all() or not a.radiation_db.eq('PVGIS-SARAH3').all() or not a.meteo_db.eq('ERA5').all():
        raise ValueError('Sabit referans parametreleri uyuşmuyor.')
    meta=m.merge(a[['experiment_id','city','scenario','tilt_angle']],on='experiment_id',suffixes=('_m','_a'),validate='many_to_one')
    if any(not meta[f'{c}_m'].eq(meta[f'{c}_a']).all() for c in ['city','scenario','tilt_angle']):
        raise ValueError('Aylık ve yıllık deney kimlikleri uyuşmuyor.')
    sums=m.groupby('experiment_id').E_m.sum().reindex(a.experiment_id).to_numpy()
    if not np.allclose(sums,a.E_y.to_numpy(),rtol=0,atol=.1):
        raise ValueError('Aylık ve yıllık enerji toplamları uyuşmuyor.')
    a=a.assign(specific=a.E_y/a.peak_power, cf=100*a.E_y/(a.peak_power*8760), pr=100*a.E_y/(a.peak_power*a['H(i)_y']), cv=100*a.SD_y/a.E_y)
    m=m.assign(month_label=m.month.map(dict(enumerate(MONTHS,1))), season=m.month.map(SEASON_MAP))
    m['cv_month']=100*m.SD_m/m.E_m.replace(0,np.nan)
    return a,m,cities


def household(monthly, annual, demand):
    if demand<=0: raise ValueError('Tüketim pozitif olmalı.')
    d=monthly.sort_values('month').copy()
    d['consumption']=float(demand)
    d['balance']=d.E_m-d.consumption
    d['surplus']=d.balance.clip(lower=0)
    d['deficit']=(-d.balance).clip(lower=0)
    return d, dict(ratio=100*annual/(12*demand), net=annual-12*demand, adequate=int((d.balance>=0).sum()), surplus=d.surplus.sum(), deficit=d.deficit.sum())


def external(root):
    p=pd.read_csv(root/'outputs/tables/pvgis_horizontal_irradiation.csv')
    g=pd.read_csv(root/'data/raw/global_solar_atlas/gsa_ghi.csv')
    c=p[['city','pvgis_ghi_kwh_m2_year']].merge(g[['city','ghi_kwh_m2_year']],on='city',validate='one_to_one',how='inner').rename(columns={'pvgis_ghi_kwh_m2_year':'PVGIS','ghi_kwh_m2_year':'Global Solar Atlas'})
    if len(c)!=7 or not np.isfinite(c[['PVGIS','Global Solar Atlas']].to_numpy(dtype=float)).all() or not (c[['PVGIS','Global Solar Atlas']]>0).all().all():
        raise ValueError('PVGIS ve GSA için yedi geçerli GHI kaydı gerekli.')
    c['difference']=c['Global Solar Atlas']-c.PVGIS
    c['relative']=100*c.difference/c.PVGIS
    return c.sort_values('PVGIS',ascending=False), g


def tr(x, decimals=2):
    return f'{x:,.{decimals}f}'.translate(str.maketrans(',.','.,'))


def figstyle(fig, y=None):
    fig.update_layout(
        template='plotly_white',
        margin=dict(l=15,r=15,t=60,b=20),
        font=dict(family='Inter, Segoe UI, Arial',size=13,color='#243746'),
        legend_title_text='',
        hoverlabel=dict(namelength=-1),
        paper_bgcolor='white',
        plot_bgcolor='white'
    )
    fig.update_xaxes(showgrid=True, gridcolor='rgba(23,50,77,0.08)')
    fig.update_yaxes(showgrid=True, gridcolor='rgba(23,50,77,0.08)')
    if y:
        fig.update_yaxes(title_text=y)
    return fig


def main():
    import streamlit as st
    st.set_page_config(page_title='SOLAR-TR | Güneş enerjisi karar desteği',page_icon='☀️',layout='wide',initial_sidebar_state='expanded')
    st.markdown('''<style>
    .block-container {padding-top: 1.2rem; padding-bottom: 2rem; max-width: 1450px;}
    [data-testid="stSidebar"] {background: linear-gradient(180deg,#f7f9fc 0%, #ffffff 100%); border-right:1px solid rgba(120,140,145,.20);}
    [data-testid="stSidebar"] .stRadio label {font-size: 0.95rem;}
    [data-testid="stMetric"] {
        background: white;
        border:1px solid rgba(120,140,145,.22);
        border-radius:16px;
        padding:14px 16px;
        box-shadow:0 4px 14px rgba(17,33,56,.04);
    }
    .solar-hero {
        padding:28px 30px;
        border-radius:22px;
        background: linear-gradient(120deg,#17324D 0%, #1E5F74 55%, #2A9D8F 100%);
        color:white;
        margin-bottom:14px;
        box-shadow:0 16px 36px rgba(23,50,77,.18);
    }
    .solar-hero h1 {color:white;margin:0;font-size:2.1rem;padding:0;font-weight:700;}
    .solar-hero p {margin:.55rem 0 0;color:#e8f7f4;font-size:1rem;}
    .badge-row {display:flex; gap:10px; flex-wrap:wrap; margin-top:14px;}
    .badge {
        padding:8px 12px;
        border-radius:999px;
        background:rgba(255,255,255,.14);
        border:1px solid rgba(255,255,255,.18);
        font-size:.92rem;
        color:white;
    }
    .section-card {
        background:#ffffff;
        border:1px solid rgba(120,140,145,.18);
        border-radius:18px;
        padding:18px 18px 8px 18px;
        box-shadow:0 4px 18px rgba(17,33,56,.04);
        margin-bottom:12px;
    }
    .section-title {font-size:1.05rem; font-weight:700; color:#17324D; margin-bottom:8px;}
    .mini-note {color:#637381; font-size:.92rem;}
    hr {margin-top:1rem; margin-bottom:1rem;}
    </style>''',unsafe_allow_html=True)

    try:
        root=root_path(); a,m,cities=load_core(root)
    except Exception as e:
        st.error(f'Veri yüklenemedi: {e}')
        st.stop()
        return

    ref=a[a.scenario=='S2'].sort_values('E_y',ascending=False)
    order=ref.city.tolist()

    if 'page' not in st.session_state:
        st.session_state.page='Genel Bakış'

    with st.sidebar:
        st.markdown('## ☀️ SOLAR-TR')
        st.caption('S4IF • Bitirme projesi')
        st.markdown('<div class="section-card"><div class="section-title">Hızlı gezinme</div><div class="mini-note">Aşağıdaki menü üst bölümde de yer alır. Buradan da sayfa değiştirebilirsin.</div></div>', unsafe_allow_html=True)
        sidebar_page = st.radio(
            'Analiz bölümü',
            PAGES,
            index=PAGES.index(st.session_state.page),
            label_visibility='collapsed',
            key='sidebar_page'
        )
        st.session_state.page = sidebar_page
        st.divider()
        st.markdown('<div class="section-card"><div class="section-title">Proje özeti</div><div class="mini-note">7 şehir • 28 simülasyon • 336 aylık ortalama</div><div class="mini-note" style="margin-top:8px;">PVGIS 5.3 / SARAH-3 / ERA5 • 2005–2023 • 5 kWp • Güney • %14 sistem kayıp girdisi</div></div>', unsafe_allow_html=True)

    st.markdown(
        '''<div class="solar-hero">
        <h1>SOLAR-TR</h1>
        <p>Güneş enerjisi karar destek uygulaması • Aynı yatırım, farklı şehirler • Veri odaklı karşılaştırma</p>
        <div class="badge-row">
            <div class="badge">7 şehir</div>
            <div class="badge">4 panel eğim senaryosu</div>
            <div class="badge">28 yıllık simülasyon</div>
            <div class="badge">336 aylık ortalama kayıt</div>
        </div>
        </div>''',
        unsafe_allow_html=True
    )

    top_page = st.radio(
        'Analiz bölümü',
        PAGES,
        index=PAGES.index(st.session_state.page),
        horizontal=True,
        key='top_page'
    )
    st.session_state.page = top_page
    page = st.session_state.page

    st.markdown(f'### {page}')

    def plot(fig):
        st.plotly_chart(figstyle(fig),use_container_width=True)

    def table(df):
        st.dataframe(df,hide_index=True,use_container_width=True)

    def download(df,name):
        st.download_button('Tabloyu CSV olarak indir',df.to_csv(index=False).encode('utf-8-sig'),file_name=name,mime='text/csv')

    def select_city(key):
        return st.selectbox('Şehir',order,index=order.index('Tekirdağ'),key=key)

    def select_scenario(key):
        return st.selectbox('Panel eğimi',list(SCENARIOS),index=1,format_func=SCENARIOS.get,key=key)

    if page=='Genel Bakış':
        st.caption('Referans sistem S2: 30° eğim. Şehirler seçilen noktaları temsil eder; il geneli ortalaması değildir.')
        high=ref.iloc[0]; low=ref.iloc[-1]
        c=st.columns(4)
        c[0].metric('En yüksek üretim',f'{tr(high.E_y,0)} kWh',high.city,delta_color='off')
        c[1].metric('En düşük üretim',f'{tr(low.E_y,0)} kWh',low.city,delta_color='off')
        c[2].metric('Coğrafi üretim farkı',f'%{tr(100*(high.E_y/low.E_y-1))}')
        c[3].metric('7 şehir ortalaması',f'{tr(ref.E_y.mean(),0)} kWh')
        st.subheader('Türkiye • Seçilen konumların üretim potansiyeli')
        f=px.scatter_geo(ref,lat='latitude',lon='longitude',color='E_y',size='E_y',hover_name='city',text='city',color_continuous_scale='YlGn',size_max=25,labels={'E_y':'kWh/yıl'},projection='natural earth')
        f.update_geos(lataxis_range=[35,43],lonaxis_range=[24,46],showland=True,landcolor='#F3F0E9',showcountries=True,countrycolor='#9BA5AC',showcoastlines=True,showocean=True,oceancolor='#E7F2F7')
        f.update_traces(textposition='top center'); f.update_layout(height=430)
        plot(f)
        st.caption('Harita altlığı tarayıcıda internet bağlantısı gerektirebilir. Sayısal veriler yerel dosyalardan gelir.')
        plot(px.bar(ref.sort_values('E_y'),x='E_y',y='city',orientation='h',text_auto='.0f',title='Yıllık elektrik üretimi',labels={'city':'Şehir','E_y':'kWh/yıl'},color_discrete_sequence=[GREEN]))
        st.info(f'Aynı kurulu güç ve panel açısında {high.city}, {low.city} konumundan yaklaşık %{tr(100*(high.E_y/low.E_y-1),1)} daha fazla yıllık elektrik üretiyor (model tahmini).')

    elif page=='Şehir Analizi':
        left,right=st.columns(2)
        with left: city=select_city('city_analysis')
        with right: s=select_scenario('scenario_analysis')
        r=a[(a.city==city)&(a.scenario==s)].iloc[0]; d=m[m.experiment_id==r.experiment_id].sort_values('month')
        st.caption(f'{r.region} • {r.experiment_id} • Gerçekleştirilen simülasyon eğimi: {r.tilt_angle:g}°')
        c=st.columns(4)
        c[0].metric('Yıllık üretim',f'{tr(r.E_y)} kWh')
        c[1].metric('Özgül üretim',f'{tr(r.specific)} kWh/kWp')
        c[2].metric('Kapasite faktörü',f'%{tr(r.cf)}')
        c[3].metric('Performans oranı',f'%{tr(r.pr)}')
        c=st.columns(3)
        c[0].metric('Yıllar arası CV',f'%{tr(r.cv)}')
        c[1].metric('Panel yüzeyi ışınımı',f'{tr(r["H(i)_y"],0)} kWh/m²')
        c[2].metric('Yıllık standart sapma',f'{tr(r.SD_y)} kWh')
        plot(px.bar(d,x='month_label',y='E_m',error_y='SD_m',title='Aylık ortalama üretim ± 1 standart sapma',labels={'month_label':'Ay','E_m':'kWh/ay'},color_discrete_sequence=[GREEN]))
        st.caption('Hata çubukları aynı takvim ayının yıllar arası standart sapmasıdır; güven aralığı değildir.')
        plot(px.line(d,x='month_label',y='cv_month',markers=True,title='Aylık yıllar arası değişkenlik',labels={'month_label':'Ay','cv_month':'CV (%)'}))
        effects=pd.DataFrame({'Bileşen':['Geliş açısı','Spektral','Sıcaklık + düşük ışınım','Toplam model etkisi'],'Etki (%)':[r.l_aoi,r.l_spec,r.l_tg,r.l_total]})
        plot(px.bar(effects,x='Bileşen',y='Etki (%)',title='PVGIS model etki bileşenleri',color='Etki (%)',color_continuous_scale='Tealgrn'))
        st.caption('Toplam model etkisi %14 sistem kayıp girdisini kapsar. Bileşenler doğrudan toplanamaz.')
        download(d[['month','E_m','SD_m','cv_month']],f'{city}_{s}_aylik.csv')

    elif page=='Panel Eğim Optimizasyonu':
        city=select_city('tilt_city')
        d=a[a.city==city].sort_values('scenario').copy(); d['Açı']=d.scenario.map(SCENARIOS)
        b=d[d.scenario=='S2'].iloc[0]; opt=d[d.scenario=='S4'].iloc[0]; d['Referansa göre fark (%)']=100*(d.E_y/b.E_y-1)
        c=st.columns(3)
        c[0].metric('Optimum eğim',f'{opt.tilt_angle:g}°')
        c[1].metric('Ek yıllık üretim',f'{tr(opt.E_y-b.E_y)} kWh')
        c[2].metric('30° referansa göre',f'%{tr(100*(opt.E_y/b.E_y-1),3)}')
        plot(px.bar(d,x='Açı',y='E_y',text_auto='.0f',title=f'{city} | Yıllık eğim karşılaştırması',labels={'E_y':'kWh/yıl'},color='Açı',color_discrete_sequence=[GREEN,BLUE,GOLD,DARK]))
        table(d[['scenario','tilt_angle','E_y','Referansa göre fark (%)']].round(3).rename(columns={'scenario':'Senaryo','tilt_angle':'Eğim (°)','E_y':'Üretim (kWh/yıl)'}))
        season=m[m.city==city].groupby(['scenario','season'],as_index=False).E_m.sum(); season['Açı']=season.scenario.map(SCENARIOS)
        plot(px.bar(season,x='season',y='E_m',color='Açı',barmode='group',category_orders={'season':SEASONS,'Açı':list(SCENARIOS.values())},title='Mevsimsel üretim',labels={'season':'Mevsim','E_m':'kWh/mevsim'}))
        best=season[season.scenario!='S4'].sort_values('E_m',ascending=False).drop_duplicates('season').set_index('season').reindex(SEASONS).reset_index()
        table(best[['season','Açı','E_m']].rename(columns={'season':'Mevsim','Açı':'En iyi sabit aday','E_m':'Üretim (kWh)'}).round(2))
        st.caption('Mevsimsel en iyi aday, yalnızca 15°, 30° ve 45° arasından seçilir; gerçek sürekli açı optimizasyonu değildir.')

    elif page=='Hane Enerji Hesaplayıcısı':
        c=st.columns(2)
        with c[0]: city=select_city('home_city')
        with c[1]: s=select_scenario('home_scenario')
        mode=st.radio('Tüketim profili',['T1 — 150 kWh/ay','T2 — 250 kWh/ay','T3 — 400 kWh/ay','Özel tüketim'],index=2,horizontal=True)
        demand=st.slider('Aylık elektrik tüketimi (kWh)',50,1500,400,25) if mode=='Özel tüketim' else {'T1 — 150 kWh/ay':150,'T2 — 250 kWh/ay':250,'T3 — 400 kWh/ay':400}[mode]
        r=a[(a.city==city)&(a.scenario==s)].iloc[0]; d,k=household(m[m.experiment_id==r.experiment_id],r.E_y,demand)
        c=st.columns(3)
        c[0].metric('Yıllık üretim',f'{tr(r.E_y)} kWh')
        c[1].metric('Yıllık tüketim',f'{tr(demand*12,0)} kWh')
        c[2].metric('Üretim / tüketim',f'%{tr(k["ratio"])}')
        c=st.columns(3)
        c[0].metric('Yeterli ortalama ay',f'{k["adequate"]}/12')
        c[1].metric('Yıllık net denge',f'{tr(k["net"])} kWh')
        c[2].metric('Aylık açıklar toplamı',f'{tr(k["deficit"])} kWh')
        f=go.Figure()
        f.add_bar(x=d.month_label,y=d.E_m,name='Üretim',marker_color=GREEN)
        f.add_scatter(x=d.month_label,y=d.consumption,mode='lines+markers',name='Tüketim',line=dict(color=GOLD,dash='dash'))
        f.update_layout(title='Aylık üretim ve tüketim',yaxis_title='kWh/ay')
        plot(f)
        f=go.Figure(go.Bar(x=d.month_label,y=d.balance,marker_color=[GREEN if x>=0 else RED for x in d.balance]))
        f.update_layout(title='Aylık enerji dengesi',yaxis_title='kWh/ay')
        plot(f)
        st.write(f'Aylık enerji fazlalarının toplamı: **{tr(k["surplus"])} kWh**.')
        st.warning('Uzun dönem aylık ortalamaları ve sabit varsayımsal tüketim karşılaştırılır. Gerçek öz tüketim, şebeke alış/satış miktarı, fatura tasarrufu veya enerji bağımsızlığı hesaplanmaz.')
        download(d[['month','E_m','consumption','balance','surplus','deficit']],f'{city}_{s}_hane.csv')

    elif page=='Kaynak Karşılaştırması':
        try:
            d,g=external(root)
        except Exception as e:
            st.warning(f'Kaynak karşılaştırması yüklenemedi: {e}')
            return
        c=st.columns(3)
        c[0].metric('Ortalama mutlak fark',f'{tr(d.difference.abs().mean())} kWh/m²')
        c[1].metric('Ortalama mutlak göreli fark',f'%{tr(d.relative.abs().mean())}')
        c[2].metric('Spearman sıralama uyumu',tr(d.PVGIS.corr(d['Global Solar Atlas'],method='spearman'),4))
        plot(px.bar(d,x='city',y=['PVGIS','Global Solar Atlas'],barmode='group',title='Yıllık yatay ışınım (GHI)',labels={'city':'Şehir','value':'kWh/m²/yıl'},color_discrete_sequence=[BLUE,GOLD]))
        f=go.Figure(go.Bar(x=d.relative,y=d.city,orientation='h',marker_color=[GREEN if v>=0 else RED for v in d.relative]))
        f.update_layout(title='PVGIS referansına göre GSA farkı',xaxis_title='Göreli fark (%)')
        plot(f)
        table(d.round(3))
        download(d,'solar_tr_ghi_karsilastirma.csv')
        ext=root/'data/raw/global_solar_atlas/gsa_extended.csv'
        if ext.is_file():
            try:
                x=pd.read_csv(ext)
                angles=a[a.scenario=='S4'][['city','tilt_angle']].merge(x[['city','opta_deg','temp_c']],on='city',validate='one_to_one')
                angles['fark']=abs(angles.tilt_angle-angles.opta_deg)
                st.subheader('Optimum açı karşılaştırması')
                plot(px.bar(angles,x='city',y=['tilt_angle','opta_deg'],barmode='group',labels={'city':'Şehir','value':'Eğim (°)'},title='PVGIS (tilt_angle) ve GSA (opta_deg)'))
                st.caption(f'Ortalama mutlak açı farkı: {tr(angles.fark.mean())}°. Model varsayımları farklı olabilir.')
            except Exception as e:
                st.warning(f'Genişletilmiş GSA dosyası okunamadı: {e}')
        st.info('GEPA şehir değerleri mevcut çalışmada doğrulanmadığından sayısal uyum hesabına dahil edilmedi. GSA ve PVGIS dönemleri, yöntemleri ve çözünürlükleri farklı olabilir. Tekirdağ konumları küçük miktarda farklıdır. Bu karşılaştırma saha doğrulaması değildir.')
        st.caption('PVGIS: 2005–2023, yatay yüzey, ufuk gölgesi kapalı. GSA v2.13: uzun dönem ortalaması, 2025 sonuna kadar; konuma özgü başlangıç yılı doğrulanmadı.')

    else:
        st.subheader('Deney tasarımı')
        table(pd.DataFrame({'Parametre':['Şehir','Senaryo','PV sistemi','Veri dönemi','Yıllık / aylık kayıt','Panel yönü ve kayıp girdisi'],'Değer':['7 seçili şehir merkezi','15°, 30°, 45°, optimum','5 kWp kristal silisyum, serbest montaj, bataryasız','2005–2023','28 / 336','Güney / %14']}))
        st.markdown('**Hesaplama yöntemleri**')
        st.latex(r'Y_f=E_y/P_{STC}')
        st.latex(r'CF=100 E_y/(8760 P_{STC})')
        st.latex(r'PR=100\,(E_y/P_{STC})/(H_{POA}/G_{STC})')
        st.latex(r'CV=100\,SD_y/E_y')
        st.caption('Referans ışınım G_STC = 1 kW/m². CF için standart 8760 saat/yıl kullanılmıştır.')
        st.markdown('**Sınırlılıklar:** Uzun dönem model tahminleri kullanılmıştır; şehir geneline genelleme yapılmaz. Saatlik tüketim, batarya, maliyet, tarife, gölgelenmenin çatıya özgü etkileri ve saha ölçümleri kapsam dışındadır. GHI ile eğimli panel yüzeyi ışınımı ayrı değişkenlerdir.')
        st.markdown('[PVGIS API dokümantasyonu](https://joint-research-centre.ec.europa.eu/photovoltaic-geographical-information-system-pvgis/using-pvgis-5/api-non-interactive-service_en) · [Global Solar Atlas](https://globalsolaratlas.info/map) · [GEPA](https://gepa.enerji.gov.tr/)')
        st.subheader('Araştırma verilerini indir')
        st.download_button('Yıllık temiz veri (28 kayıt)',(root/'data/processed/annual_clean.csv').read_bytes(),'annual_clean.csv','text/csv')
        st.download_button('Aylık temiz veri (336 kayıt)',(root/'data/processed/monthly_clean.csv').read_bytes(),'monthly_clean.csv','text/csv')
        report=root/'outputs/tables/data_validation_report.csv'
        if report.is_file():
            v=pd.read_csv(report)
            st.write(f'Önceki veri doğrulama raporu: **{(v.status=="PASS").sum()}/{len(v)}** başarılı kontrol.')
            st.download_button('Doğrulama raporu',report.read_bytes(),'data_validation_report.csv','text/csv')

    st.divider()
    st.caption(SOURCE+' | SOLAR-TR • Model tabanlı araştırma; yatırım getirisi garantisi değildir.')


if __name__=='__main__':
    main()
