#!/bin/bash
# Planche côte à côte : réf puis version, vue par vue. Usage : bash outils/comparer.sh 06 [couleur]
V=$1; S=${2:+-$2}; D=vues-v$V$S; R=vues-ref${S:-"-gris"}
A=()
for i in 01 02 03 04 05 06 07 08; do
  r=$(ls $R/vue-$i-* 2>/dev/null | head -1); v=$(ls $D/vue-$i-* 2>/dev/null | head -1)
  [ -n "$r" ] && cp "$r" /tmp/cmp_${i}a_REF.png && A+=(/tmp/cmp_${i}a_REF.png)
  [ -n "$v" ] && cp "$v" /tmp/cmp_${i}b_v$V.png && A+=(/tmp/cmp_${i}b_v$V.png)
done
bash outils/rendu.sh outils/planche.py images "${A[@]}" -o $D/planche-comparaison.png --titre "réf (a) contre v$V (b) $2" --cote 1568
