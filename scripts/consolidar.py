"""
Script para consolidar novos CSVs do MV Soul no parquet da base histórica.
Execute sempre que houver novo extrato disponível.

Uso:
    python scripts/consolidar.py --pasta /caminho/para/csvs
"""
import pandas as pd
import glob
import os
import argparse

COLS = ['AVISO_CIRURGICO','EMPRESA','CONVENIO','CENTRO_CIRURGICO',
        'TP_CIRURGIA','ESPECIALIDADE','GRUPO_CIRURGIA','MES_ENTRADA']

def consolidar(pasta_csvs, saida="data/cirurgias_consolidado.parquet"):
    files = sorted(glob.glob(os.path.join(pasta_csvs, "*.csv")))
    if not files:
        print("Nenhum CSV encontrado.")
        return

    frames = []
    for f in files:
        try:
            df = pd.read_csv(f, encoding='utf-16-le', sep=';',
                             usecols=COLS, low_memory=False)
            frames.append(df)
            print(f"  ✓ {os.path.basename(f)}: {len(df)} linhas")
        except Exception as e:
            print(f"  ✗ {os.path.basename(f)}: {e}")

    raw = pd.concat(frames, ignore_index=True)
    raw = raw[raw['EMPRESA'] == 'ICHC']
    raw = raw.drop_duplicates(subset='AVISO_CIRURGICO')
    raw['MES_ENTRADA'] = pd.to_datetime(raw['MES_ENTRADA'], dayfirst=True, errors='coerce')
    raw['ANO'] = raw['MES_ENTRADA'].dt.year
    raw['MES'] = raw['MES_ENTRADA'].dt.month

    raw.to_parquet(saida, index=False)
    size = os.path.getsize(saida) / 1024 / 1024
    print(f"\n✅ Parquet salvo em '{saida}' | {len(raw):,} registros | {size:.1f} MB")

if __name__ == "__main__":
    parser = argparse.ArgumentParser()
    parser.add_argument("--pasta", default=".", help="Pasta com os arquivos CSV")
    args = parser.parse_args()
    consolidar(args.pasta)
