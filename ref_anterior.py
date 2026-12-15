"""Data de corte do ano anterior nas comparações.
Regra do Yghor (15/12/2026, reta final do ano): em dezembro, comparar com o ano anterior até 31/12
(mês de dezembro inteiro e ano inteiro), não mais até o mesmo dia do calendário. Nos outros meses,
o mesmo dia do ano anterior."""
import pandas as pd


def ref_anterior(ref):
    if ref.month == 12:
        return ref.replace(year=ref.year - 1, month=12, day=31)
    if isinstance(ref, pd.Timestamp):
        return ref - pd.DateOffset(years=1)
    try:
        return ref.replace(year=ref.year - 1)
    except ValueError:  # 29/02
        return ref.replace(year=ref.year - 1, day=28)
