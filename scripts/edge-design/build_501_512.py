from design_helpers import PROBLEMS,case,problem,emit
out=[]
def ans(pid): return PROBLEMS[pid]['answer_sql']
def add(pid,r,ds): out.append(problem(pid,r,[case(pid,i+2,*d) for i,d in enumerate(ds)]))

add(10222,'家具/制造商主键唯一，制造记录复合键非NULL且两FK完整；未制造包括无任何关联者。',[
 ('制造与未制造区分','仅家具1有制造记录，家具2/3未制造。',{'manufacturer':[(1,2000,'M',1,1)],'furniture':[(1,'made',1,10),(2,'empty',1,0),(3,'other',1,30)],'furniture_manufacte':[(1,1,20)]},['Market_Rate','name'],[[0,'empty'],[30,'other']],'制造子集{1}，返回2/3含零市场价家具。',ans(10222).replace('NOT `Furniture_ID` IN','`Furniture_ID` IN'),'错误返回已制造1。'),
 ('制造记录全空','空子查询所有家具均未制造。',{'manufacturer':[(1,2000,'M',1,1)],'furniture':[(9,'A',1,9),(2,'B',1,2)]},['Market_Rate','name'],[[9,'A'],[2,'B']],'制造表空，两个家具都满足NOT IN。',ans(10222).replace('NOT `Furniture_ID` IN','`Furniture_ID` IN'),'IN空集返回空错误。')])

def season(i,c): return (i,'P','Pos',1,1,1,'D',c)
collegebase={'country':[(1,'Country','Capital','Lang')],'team':[(1,'Team')]}
add(10223,'Season主键REAL唯一，Country和Team引用完整；College出现频率排序取3，case频率不同避免无定义并列。',[
 ('四大学截断第三','A4/B3/C2/D1，取前三。',dict(collegebase,match_season=[season(1,'A'),season(2,'A'),season(3,'A'),season(4,'A'),season(5,'B'),season(6,'B'),season(7,'B'),season(8,'C'),season(9,'C'),season(10,'D')]),['College'],[['A'],['B'],['C']],'频率4/3/2/1，前三A/B/C。',ans(10223).replace('COUNT(*) DESC','COUNT(*) ASC'),'最少前三D/C/B错误。'),
 ('不足三组全部保留','只有A3/B1两组都返回。',dict(collegebase,match_season=[season(1,'A'),season(2,'A'),season(3,'A'),season(4,'B')]),['College'],[['A'],['B']],'总两大学，A3先B1，无第三组。',ans(10223).replace('LIMIT 3','LIMIT 1'),'错误只A漏B。')])

def enzyme(i): return (i,'E'+str(i),'L','P','C',0,'N')
medbase={'medicine':[(1,'A','T','Y'),(2,'B','T','N'),(3,'Idle','T','N')],'enzyme':[enzyme(1),enzyme(2),enzyme(3)]}
add(10224,'药物/酶主键及interaction复合键唯一，两FK完整；按交互记录数DESC，零交互药物不返回。',[
 ('交互数与批准无关','未批准药物两交互先批准药物一交互。',dict(medbase,medicine_enzyme_interaction=[(1,2,'x'),(2,2,'x'),(3,1,'x')]),['id','Name','FDA_approved'],[[2,'B','N'],[1,'A','Y']],'药物2两记录，1一记录，3零不输出；按2/1。',ans(10224).replace('COUNT(*) DESC','COUNT(*) ASC'),'按少数排序错误。'),
 ('交互类型重复不去重','同类型多个酶各一次，不能按类型去重。',dict(medbase,medicine_enzyme_interaction=[(1,1,'same'),(2,1,'same'),(3,1,'same'),(1,2,'other')]),['id','Name','FDA_approved'],[[1,'A','Y'],[2,'B','N']],'药物1三酶同type仍计3，2计1。',ans(10224).replace('COUNT(*) DESC','COUNT(*) ASC'),'升序先B再A错误。')])

ratingbase={'Movie':[(1,'A',2000,'D'),(2,'B',2000,'D'),(3,'Idle',2000,'D')],'Reviewer':[(1,'Brittany Harris'),(2,'Other')]}
wrongrating="SELECT r.mID,AVG(r.stars) FROM Rating r JOIN Reviewer v ON r.rID=v.rID WHERE v.name<>'Brittany Harris' GROUP BY r.mID"
add(10225,'Rating无主键允许独立重复记录，两个FK完整；只要某电影有指定评审人任何评分就整电影排除，不是仅删该评分行。',[
 ('排除整电影','电影1两评审人其中指定人，则整电影1排除。',dict(ratingbase,Rating=[(1,1,5,'2024-01-01'),(2,1,1,'2024-01-01'),(2,2,2,'2024-01-01'),(2,2,4,'2024-01-02')]),['mID','AVG(`stars`)'],[[2,3]],'电影1出现在指定评审子集被整体排除；电影2平均(2+4)/2=3。',wrongrating,'仅删Brittany评分仍保留电影1平均1，错误。'),
 ('重复评分记录参与平均','无指定评审的两同分与一异分均计。',dict(ratingbase,Rating=[(2,2,1,'2024-01-01'),(2,2,1,'2024-01-01'),(2,2,4,'2024-01-02')]),['mID','AVG(`stars`)'],[[2,2]],'三独立评分总6/3=2，指定评审集合为空。',ans(10225).replace('AVG(`stars`)','AVG(DISTINCT `stars`)'),'去重评分错均(1+4)/2=2.5。')])

museum=[(1,'M1',1,'2000'),(2,'M2',1,'2000')]
add(10226,'访客/馆主键唯一，visit复合唯一两FK完整；按一条visit购票数最大而非总票，唯一最大。',[
 ('单次和累计不同','A两次4票合8，B单次7票应B。',{'museum':museum,'visitor':[(1,'A',1,20),(2,'B',1,30)],'visit':[(1,1,4,4),(2,1,4,4),(1,2,7,7)]},['name','age'],[['B',30]],'单记录最大7是B，A两访问各4虽累计8不决定。','SELECT v.name,v.age FROM visitor v JOIN visit x ON v.ID=x.visitor_ID GROUP BY v.ID,v.name,v.age ORDER BY SUM(x.Num_of_Ticket) DESC LIMIT 1','按累计8选A错误。'),
 ('花费与票数不同','少票花费多不能当最多票。',{'museum':museum,'visitor':[(1,'Few',1,20),(2,'Many',1,40)],'visit':[(1,1,1,100),(1,2,2,1)]},['name','age'],[['Many',40]],'Many2票>Few1票，花费不影响。',ans(10226).replace('`t2`.`num_of_ticket` DESC','`t2`.`Total_spent` DESC'),'误按花费选Few。')])

def song(n,a,lang): return (n,a,'Country',None,None,1,lang,'2024-01-01',1)
artistbase={'artist':[('A','C','G',None),('B','C','G',None),('Idle','C','G',None)]}
add(10227,'artist主键，song_name主键，song.artist FK完整，file/genre可NULL；只english记录计每歌手≥1，非英语不计。',[
 ('语言过滤且至少一首','A英2非英1，B仅非英，只有A2。',dict(artistbase,song=[song('a1','A','english'),song('a2','A','english'),song('a3','A','spanish'),song('b1','B','spanish')]),['artist_name','COUNT(*)'],[['A',2]],'A英语两首，B零英语、Idle零歌均不输出。',ans(10227).replace("WHERE `t2`.`languages` = 'english'",'WHERE 1=1'),'非英计入使A3/B1错误。'),
 ('恰好一首也保留','A一英、B两英都报告。',dict(artistbase,song=[song('a1','A','english'),song('b1','B','english'),song('b2','B','english')]),['artist_name','COUNT(*)'],[['A',1],['B',2]],'A1/B2都>=1。',ans(10227).replace('HAVING COUNT(*) >= 1','HAVING COUNT(*) > 1'),'错误漏单曲A。')])

def festival(i,r): return (i,'F','date','Cat',None,r)
add(10228,'music_festival ID唯一，Volume可NULL；RESULT包含NULL组，按记录数DESC，不忽略NULL结果记录。',[
 ('结果分组频率','Won3/Nom2/Lost1频次依次。',{'music_festival':[festival(1,'Won'),festival(2,'Won'),festival(3,'Won'),festival(4,'Nom'),festival(5,'Nom'),festival(6,'Lost')]},['RESULT','COUNT(*)'],[['Won',3],['Nom',2],['Lost',1]],'每独立ID计一，次数3/2/1降序。',ans(10228).replace('COUNT(*) DESC','COUNT(*) ASC'),'反向排序。'),
 ('NULL结果组','NULL组两记录计2，Won一计1。',{'music_festival':[festival(1,None),festival(2,None),festival(3,'Won')]},['RESULT','COUNT(*)'],[[None,2],['Won',1]],'NULL按组聚合两个ID，优先于Won1。',ans(10228).replace('COUNT(*)','COUNT(Result)'),'NULL列count为0且排序错误。')])

def musical(i,r): return (i,'M',2024,'A','C','N',r)
add(10229,'musical ID唯一；按结果记录数取唯一最大，actor无关且可空。',[
 ('多种结果众数','Won3/Nom2/Lost1选Won。',{'musical':[musical(1,'Won'),musical(2,'Won'),musical(3,'Won'),musical(4,'Nom'),musical(5,'Nom'),musical(6,'Lost')]},['RESULT'],[['Won']],'Won记录3唯一最大。',ans(10229).replace('COUNT(*) DESC','COUNT(*) ASC'),'最少组Lost被错选。'),
 ('NULL可成为最大组','NULL两条与Won一条，NULL最大。',{'musical':[musical(1,None),musical(2,None),musical(3,'Won')]},['RESULT'],[[None]],'NULL组2，Won组1，返回NULL。',ans(10229).replace('COUNT(*) DESC','COUNT(Result) DESC'),'NULL不计count错误选Won。')])

add(10230,'Friend双列主键FK完整；按student端name Kyle过滤，关系方向按表记录，不自动反向；同名好友不去重。',[
 ('方向与指定姓名','只有Kyle作为student的出边，入边不算。',{'Highschooler':[(1,'Kyle',9),(2,'A',10),(3,'B',11)],'Friend':[(1,2),(3,1)]},['name'],[['A']],'Kyle1出边friend2=A；B→Kyle是入边不返回B。',ans(10230).replace("`t2`.`name` = 'Kyle'","`t3`.`name` = 'Kyle'"),'方向倒转返回Kyle而非A。'),
 ('同名好友两个ID','两个好友同名仍两个Friend记录。',{'Highschooler':[(1,'Kyle',9),(2,'same',10),(3,'same',11)],'Friend':[(1,2),(1,3)]},['name'],[['same'],['same']],'Kyle两不同friendID2/3，投影同名两行。',ans(10230).replace('SELECT `t3`.`name`','SELECT DISTINCT `t3`.`name`'),'distinct错误只有一行。')])

def person(n,a): return (n,a,'C','G','J')
add(10231,'Person名字主键，PersonFriend无键允许重复；依据friend年龄与全Person平均比较，owner名distinct。',[
 ('平均等界及朋友与本人不同','年龄10/20/30平均20，只有friend年龄10是年轻。',{'Person':[person('Low',10),person('Equal',20),person('High',30)],'PersonFriend':[('High','Low',2020),('Low','Equal',2020)]},['name'],[['High']],'High有Low10<20朋友；Low的Equal20不严格低。',ans(10231).replace('`t1`.`age` <','`t1`.`age` <='),'误收Low的等均年龄朋友。'),
 ('多年轻朋友owner去重','同owner两条年轻朋友只返回一次。',{'Person':[person('Owner',40),person('Y1',10),person('Y2',10)],'PersonFriend':[('Owner','Y1',2020),('Owner','Y2',2020),('Owner','Y1',2021)]},['name'],[['Owner']],'均20，Y1/Y2均10，Owner三关联命中但distinct一行。',ans(10231).replace('SELECT DISTINCT','SELECT'),'三关联输出Owner三次。')])

def event(i,d): return (i,d,'V','E',1)
def journalist(i,n): return (i,n,'C','30',1)
add(10232,'news_report复合主键与event/journalist两FK完整；每报告关联返回，重复名称日期也不能去重。',[
 ('交叉ID正确匹配','记者和eventID不必相同，分别匹配。',{'event':[event(1,'D1'),event(2,'D2')],'journalist':[journalist(1,'J1'),journalist(2,'J2')],'news_report':[(1,2,'x'),(2,1,'x')]},['Name','Date'],[['J1','D2'],['J2','D1']],'记者1报事件2→J1/D2，记者2报1→J2/D1。',ans(10232).replace('`t1`.`Event_ID` = `t2`.`Event_ID`','`t1`.`journalist_ID` = `t2`.`Event_ID`'),'误按记者ID连接日期倒置。'),
 ('同日期事件保留重复结果','一记者报道两不同事件但日期同，结果两行。',{'event':[event(1,'D'),event(2,'D')],'journalist':[journalist(1,'J')],'news_report':[(1,1,'x'),(1,2,'x')]},['Name','Date'],[['J','D'],['J','D']],'两个不同report键返回两J/D。',ans(10232).replace('SELECT `t3`.`Name`','SELECT DISTINCT `t3`.`Name`'),'去重结果错误只有一行。')])

def orchestra(i,c): return (i,'O'+str(i),None,c,2000,'CD')
add(10233,'orchestra主键，Conductor_ID允许NULL；按Record_Company记录数分组含NULL，公司相同不代表仅一次。',[
 ('不同公司计数','A两个独立乐团，B一个。',{'orchestra':[orchestra(1,'A'),orchestra(2,'A'),orchestra(3,'B')]},['Record_Company','COUNT(*)'],[['A',2],['B',1]],'A IDs1/2共2，B ID3共1。',ans(10233).replace('COUNT(*)','COUNT(DISTINCT Record_Company)'),'把公司distinct当团数都1。'),
 ('NULL公司记录计数','未知公司两乐团也是NULL组2。',{'orchestra':[orchestra(1,None),orchestra(2,None),orchestra(3,'A')]},['Record_Company','COUNT(*)'],[[None,2],['A',1]],'NULL两记录形成独立组计2，A1。',ans(10233).replace('COUNT(*)','COUNT(Record_Company)'),'NULL列被忽略错误0。')])
emit(out)
