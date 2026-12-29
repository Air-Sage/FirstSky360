#!/bin/bash
set -euo pipefail
dst=work/qa
clang++ -Isrc -std=c++17 -O2 src/hand06/contact.cpp -o "$dst/contact_live"
"$dst/contact_live" 3020 3226 1 > "$dst/contact_live.tsv"
awk '$1>=3025&&$1<=3027{print}
     $3>0&&!seen{f=$1;seen=1}
     $1>=3026&&$1<=3225&&($2<-.91||$2>1||!$3){bad++}
     END{printf "first F%.1f, t=%.6fs, off-target=%d\n",f,f*1001/24000,bad;exit(f!=3026||bad!=0)}' "$dst/contact_live.tsv"
