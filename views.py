import requests
from django.shortcuts import render

def analiz_yap(ev_ad, dep_ad, e_s, d_s):
    # İstatistiksel Verileri Hazırla
    oynanan_ev = max(e_s.get('playedGames', 1), 1)
    oynanan_dep = max(d_s.get('playedGames', 1), 1)
    
    ev_hucum = e_s.get('goalsFor', 0) / oynanan_ev
    ev_savunma = e_s.get('goalsAgainst', 0) / oynanan_ev
    dep_hucum = d_s.get('goalsFor', 0) / oynanan_dep
    dep_savunma = d_s.get('goalsAgainst', 0) / oynanan_dep
    
    sira_farki = d_s.get('position', 10) - e_s.get('position', 10)

    # --- KG (Karşılıklı Gol) Düzeltilmiş Mantık ---
    # Sadece bir takımın gol atması yetmez, iki tarafın da istatistiksel onayı gerekir.
    kg_var_mi = False
    if (ev_hucum > 1.4 and dep_hucum > 1.2): # İki taraf da gol yollarında aktifse
        kg_var_mi = True
    elif (ev_savunma > 1.5 and dep_hucum > 1.0) and (dep_savunma > 1.5 and ev_hucum > 1.0): # Savunmalar çok zayıfsa
        kg_var_mi = True
    
    kg_sonuc = "Evet" if kg_var_mi else "Hayır"

    # --- Skor ve Senaryo Belirleme ---
    if sira_farki > 10:
        skor, ust, yorum = "3 - 0", "2.5 Üst", f"{ev_ad} rakibine oranla çok formda, baskın bir galibiyet."
    elif sira_farki > 0:
        skor, ust, yorum = "2 - 1", "2.5 Üst", f"{ev_ad} saha avantajıyla favori ancak {dep_ad} direnecektir."
    elif abs(sira_farki) < 3:
        skor, ust, yorum = "1 - 1", "2.5 Alt", "İki denk takımın mücadelesinde beraberlik ön planda."
    else:
        skor, ust, yorum = "0 - 2", "2.5 Alt", f"{dep_ad} deplasmanda olmasına rağmen daha kaliteli kadroya sahip."

    guven = round(min(99.0, 84 + (abs(sira_farki) * 0.7)), 1)
    
    return {
        "skor": skor,
        "kg": kg_sonuc,
        "ust": ust,
        "yorum": yorum,
        "guven": guven,
        "ev_guc": round(ev_hucum * 25, 0),
        "dep_guc": round(dep_hucum * 25, 0),
        "vip": guven >= 95
    }

def ana_sayfa(request):
    api_key = '8da6809c2a1a4abe8e965fd00e4be2a1'
    headers = {'X-Auth-Token': api_key}
    ligler = ['PL', 'PD']
    tum_maclar = []
    
    try:
        for lig in ligler:
            st_data = requests.get(f'https://api.football-data.org/v4/competitions/{lig}/standings', headers=headers).json()
            sira_tablosu = {item['team']['shortName']: item for item in st_data['standings'][0]['table']}

            m_data = requests.get(f'https://api.football-data.org/v4/competitions/{lig}/matches?status=SCHEDULED', headers=headers).json()
            
            for m in m_data.get('matches', [])[:10]:
                ev = m['homeTeam']['shortName']
                dep = m['awayTeam']['shortName']
                e_stats = sira_tablosu.get(ev, {'position': 10})
                d_stats = sira_tablosu.get(dep, {'position': 10})
                
                tum_maclar.append({
                    'ev_adi': ev, 'dep_adi': dep,
                    'ev_logo': m['homeTeam'].get('crest'),
                    'dep_logo': m['awayTeam'].get('crest'),
                    'lig': m['competition']['name'],
                    'saat': m['utcDate'][11:16],
                    'analiz': analiz_yap(ev, dep, e_stats, d_stats)
                })
    except: pass

    kupon = sorted(tum_maclar, key=lambda x: x['analiz']['guven'], reverse=True)[:3]
    return render(request, 'index.html', {'veriler': tum_maclar, 'kupon': kupon})