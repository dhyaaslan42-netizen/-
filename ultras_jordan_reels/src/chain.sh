cd /tmp/claude-0/s/555668909978/scratchpad
while [ ! -f V1.ok ] || [ ! -f bl/map_078.png ]; do sleep 3; done; sleep 2
bash full.sh 3 3 > f3.log 2>&1; bash mux.sh 3 >> f3.log 2>&1
while [ ! -f bl/DONE ]; do sleep 3; done
bash full.sh 2 4 > f2.log 2>&1; bash mux.sh 2 >> f2.log 2>&1
bash full.sh 1 4 > f1.log 2>&1; bash mux.sh 1 >> f1.log 2>&1
ls -la out V*.ok; cat f*.log
