import yfinance as yf
import pandas_ta as ta
import pandas as pd

SECTORS = {
    "Technologie": "XLK",
    "Sante": "XLV",
    "Finance": "XLF",
    "Energie": "XLE",
    "Consommation": "XLY",
    "Industrie": "XLI",
    "Immobilier": "XLRE",
    "Utilities": "XLU",
    "Materiaux": "XLB",
    "Telecom": "XLC",
}

def analyze_sector(sector, etf):
    df = yf.download(etf, period="3mo", interval="1d", progress=False)
    
    close = df["Close"].squeeze()
    
    ema20 = ta.ema(close, length=20).iloc[-1]
    ema50 = ta.ema(close, length=50).iloc[-1]
    
    # Performance sur 1 mois
    perf_1m = ((close.iloc[-1] - close.iloc[-21]) / close.iloc[-21]) * 100
    
    # Performance sur 3 mois
    perf_3m = ((close.iloc[-1] - close.iloc[0]) / close.iloc[0]) * 100
    
    bullish = ema20 > ema50
    
    return {
        "Secteur": sector,
        "ETF": etf,
        "Tendance": "📈 Haussier" if bullish else "📉 Baissier",
        "Perf 1M (%)": round(perf_1m, 2),
        "Perf 3M (%)": round(perf_3m, 2),
    }

def main():
    print(" Scan des secteurs en cours...\n")
    
    results = []
    for sector, etf in SECTORS.items():
        data = analyze_sector(sector, etf)
        results.append(data)

    df = pd.DataFrame(results)
    
    # Trier par performance 1 mois
    df = df.sort_values("Perf 1M (%)", ascending=False)
    
    print("=" * 55)
    print("      TOP SECTEURS EN TENDANCE")
    print("=" * 55)
    print(df.to_string(index=False))
    print("=" * 55)
    
    # Afficher uniquement les haussiers
    haussiers = df[df["Tendance"] == "📈 Haussier"]
    print(f"\n✅ Secteurs haussiers : {len(haussiers)}/{len(df)}")
    for _, row in haussiers.iterrows():
        print(f"  → {row['Secteur']} | 1M: {row['Perf 1M (%)']}% | 3M: {row['Perf 3M (%)']}%")

if __name__ == "__main__":
    main()

