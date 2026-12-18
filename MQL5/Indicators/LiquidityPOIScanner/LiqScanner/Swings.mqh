//+------------------------------------------------------------------+
//| LiqScanner/Swings.mqh                                            |
//| Deteccao de swings (fractais) e ATR. Funcoes puras, sem estado.  |
//+------------------------------------------------------------------+
#ifndef LIQSCANNER_SWINGS_MQH
#define LIQSCANNER_SWINGS_MQH

//--- v[] em ordem cronologica (0 = mais antiga).
//--- Pivo de alta em i: v[i] estritamente maior que as 'left' barras anteriores
//--- e maior ou igual as 'right' barras seguintes.
//--- So e confirmado quando a barra i+right fecha -> sem repintura.
//--- Para pivos de baixa passe o array negado (-low).
bool LiqIsPivot(const double &v[], const int n, const int i, const int left, const int right)
  {
   if(i - left < 0 || i + right > n - 1)
      return(false);
   for(int k = 1; k <= left; k++)
      if(v[i - k] >= v[i])
         return(false);
   for(int k = 1; k <= right; k++)
      if(v[i + k] > v[i])
         return(false);
   return(true);
  }

//--- ATR simples (media do True Range) calculado sobre as proprias barras.
void LiqComputeATR(const MqlRates &r[], const int n, const int period, double &atr[])
  {
   ArrayResize(atr, n);
   double tr[];
   ArrayResize(tr, n);
   for(int i = 0; i < n; i++)
     {
      double hl = r[i].high - r[i].low;
      if(i == 0)
         tr[i] = hl;
      else
        {
         double pc = r[i - 1].close;
         tr[i] = MathMax(hl, MathMax(MathAbs(r[i].high - pc), MathAbs(r[i].low - pc)));
        }
     }
   double sum = 0.0;
   for(int i = 0; i < n; i++)
     {
      sum += tr[i];
      if(i >= period)
         sum -= tr[i - period];
      int cnt = MathMin(i + 1, period);
      atr[i] = sum / cnt;
     }
  }

#endif
//+------------------------------------------------------------------+
