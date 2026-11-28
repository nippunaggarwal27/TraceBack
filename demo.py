from tempfile import TemporaryDirectory
from main import TraceBack,StorageManager
import csv
from pathlib import Path
with TemporaryDirectory() as temp:
    app=TraceBack(StorageManager(temp)); app.signup('demo','DemoPass123'); app.login('demo','DemoPass123')
    lost=app.register('lost','wallet','black','library','black leather wallet')
    rows=[]
    for category,color,location,description in [('wallet','black','library','black leather wallet'),('wallet','black','library','black wallet'),('wallet','black','cafeteria','black wallet'),('wallet','brown','library','brown wallet'),('wallet','brown','hostel','brown pouch'),('bottle','black','library','black bottle')]:
        item=app.register('found',category,color,location,description)
        score=app.engine.score(lost,item); rows.append((item.id,category,color,location,description,score,score>=50))
    with Path(__file__).with_name('sample_scores.csv').open('w',newline='') as f:
        w=csv.writer(f); w.writerow(['id','category','color','location','description','score','accepted']); w.writerows(rows)
    print('Ranked results:'); print([(s,x.id) for s,x in app.matches(lost.id)])
    print('Average:',sum(r[5] for r in rows)/len(rows)); app.show_dashboard()
