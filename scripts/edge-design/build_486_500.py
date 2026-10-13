from design_helpers import PROBLEMS,case,problem,emit
out=[]
def ans(pid): return PROBLEMS[pid]['answer_sql']
def add(pid,review,ds): out.append(problem(pid,review,[case(pid,i+2,*d) for i,d in enumerate(ds)]))
def stadium(i,n): return (i,n,0,0,0,0)
def game(i,s): return (s,i,2024,'date','H','A','0','Cup')
def injury(i,g): return (g,i,'P','I','1','S')
add(10207,'完整stadium→game→injury外键链；按事故记录数而不是比赛数，唯一最大体育场避免无定义并列。',[
 ('少比赛多事故','一场三事故胜过两场两事故。',{'stadium':[stadium(1,'A'),stadium(2,'B')],'game':[game(1,1),game(2,2),game(3,2)],'injury_accident':[injury(1,1),injury(2,1),injury(3,1),injury(4,2),injury(5,3)]},['id','name'],[[1,'A']],'A三事故、B两事故，最多A；虽然B有两比赛。',ans(10207).replace('ORDER BY COUNT(*) DESC','ORDER BY COUNT(DISTINCT t2.id) DESC'),'按比赛数错误选B。'),
 ('同名体育场按ID独立','同名场不能把事故汇总成一个场。',{'stadium':[stadium(1,'same'),stadium(2,'same'),stadium(3,'other')],'game':[game(1,1),game(2,2),game(3,3)],'injury_accident':[injury(1,1),injury(2,2),injury(3,3),injury(4,3),injury(5,3),injury(6,1),injury(7,2)]},['id','name'],[[3,'other']],'same两个场各2，other场3事故唯一最多；错误按name合并same4会超过other3。',ans(10207).replace('GROUP BY `t1`.`id`, `t1`.`name`','GROUP BY `t1`.`name`'),'只按名字分组错选任一same ID。')])

def person(i,h): return (i,'P'+str(i),20,170,h)
def gymnast(i): return (i,1,1,1,1,1,1,6)
add(10208,'people和gymnast键唯一；只统计体操运动员家乡，不统计无gymnast记录人员，最大组唯一。',[
 ('非运动员不影响众数','people里B多但gymnast里A更多。',{'people':[person(1,'A'),person(2,'A'),person(3,'B'),person(4,'B'),person(5,'B')],'gymnast':[gymnast(1),gymnast(2),gymnast(3)]},['Hometown'],[['A']],'A两运动员、B一运动员；4/5仅people不算。','SELECT Hometown FROM people GROUP BY Hometown ORDER BY COUNT(*) DESC LIMIT 1','全people计数B3>A2误选B。'),
 ('NULL家乡是分组','NULL家乡两运动员也是最大组。',{'people':[person(1,None),person(2,None),person(3,'X')],'gymnast':[gymnast(1),gymnast(2),gymnast(3)]},['Hometown'],[[None]],'NULL组2，X组1，NULL最多。',ans(10208).replace('ORDER BY COUNT(*) DESC','ORDER BY COUNT(t2.Hometown) DESC'),'NULL被COUNT列忽略为0而错选X。')])

phys=[(1,'Doc','PCP',100)]
def patient(i): return (i,'P'+str(i),'Addr','Phone',i,1)
med=[(1,'Procrastin-X','B','D'),(2,'Other','B','D')]
def rx(i,p,m): return (1,p,m,'2024-01-'+str(i).zfill(2),None,'1')
add(10209,'Patient.PCP和Prescribes各外键满足；未被开指定药物包括无处方者，重复处方只影响存在性。',[
 ('指定与其他药物及无处方','未服指定药的两种情况都统计。',{'Physician':phys,'Patient':[patient(1),patient(2),patient(3)],'Medication':med,'Prescribes':[rx(1,1,1),rx(2,1,1),rx(3,2,2)]},['COUNT(*)'],[[2]],'1有指定药被排除，2只有Other、3没处方，计2。',ans(10209).replace("WHERE `t2`.`name` = 'Procrastin-X'",'WHERE 1=1'),'排除任何有处方者，错计仅3为1。'),
 ('无指定药处方集合','目标药存在但无人被开，所有患者保留。',{'Physician':phys,'Patient':[patient(1),patient(2)],'Medication':med,'Prescribes':[rx(1,1,2)]},['COUNT(*)'],[[2]],'指定药patient集合为空，所以两患者均未获指定药。',ans(10209).replace('NOT `SSN` IN','`SSN` IN'),'反向存在性得0。')])

def employee(i,j,s): return (i,'F','L','e'+str(i),None,'2020-01-01',j,s,None,None,None)
add(10210,'员工job外键存在；按职位标题分组跨jobID，AVG忽略NULL，不按总薪水或去重薪水平均。',[
 ('NULL不计平均分母','两个数字与NULL平均应15。',{'jobs':[('A','Title',0,100),('B','Vacant',0,100)],'employees':[employee(1,'A',10),employee(2,'A',20),employee(3,'A',None)]},['job_title','AVG(`salary`)'],[['Title',15]],'Title非NULL10/20平均15，Vacant无员工不输出。',ans(10210).replace('AVG(`salary`)','SUM(t1.salary)/COUNT(*)'),'把NULL也计分母得10。'),
 ('重复薪水和同标题不同job','10/10/40平均20，不能薪水去重。',{'jobs':[('A','Same',0,100),('B','Same',0,100)],'employees':[employee(1,'A',10),employee(2,'A',10),employee(3,'B',40)]},['job_title','AVG(`salary`)'],[['Same',20]],'三个Same员工总60/3=20，跨jobID合组。',ans(10210).replace('AVG(`salary`)','AVG(DISTINCT `salary`)'),'薪水去重为(10+40)/2=25。')])

add(10211,'完整Authorship复合键和三父表FK；USA且authorder=2且lname Turon；符合多关联保留多行。',[
 ('三条件独立','分别设每项条件不满足者。',{'Inst':[(1,'US','USA'),(2,'UK','UK')],'Authors':[(1,'Turon','T'),(2,'Else','E')],'Papers':[(1,'good'),(2,'wrong-country'),(3,'wrong-order'),(4,'wrong-name')],'Authorship':[(1,1,1,2),(1,2,2,2),(1,1,3,1),(2,1,4,2)]},['title'],[['good']],'只有paper1同时USA、第二作者、姓Turon。',ans(10211).replace('AND `t2`.`authorder` = 2',''),'漏作者顺序筛选误收wrong-order。'),
 ('同论文两个指定姓作者','符合两作者关联输出同标题两次。',{'Inst':[(1,'US','USA')],'Authors':[(1,'Turon','A'),(2,'Turon','B')],'Papers':[(1,'same')],'Authorship':[(1,1,1,2),(2,1,1,2)]},['title'],[['same'],['same']],'两个复合Authorship键各符合，返回两个same。',ans(10211).replace('SELECT `t3`.`title`','SELECT DISTINCT `t3`.`title`'),'distinct错误去掉一行。')])

def room(i,b,p): return (str(i),'room',1,b,2,p,'plain')
add(10212,'RoomId唯一，按bedType平均basePrice忽略NULL；同价独立房间计入。',[
 ('NULL价格与独立类型','Queen非NULL10/20平均15。',{'Rooms':[room(1,'Queen',10),room(2,'Queen',20),room(3,'Queen',None),room(4,'King',50)]},['bedType','AVG(`basePrice`)'],[['Queen',15],['King',50]],'Queen(10+20)/2=15；King唯一50。',ans(10212).replace('AVG(`basePrice`)','SUM(basePrice)/COUNT(*)'),'NULL分母错使Queen10。'),
 ('同价房间不去重','价格10两房40一房平均20。',{'Rooms':[room(1,'Twin',10),room(2,'Twin',10),room(3,'Twin',40)]},['bedType','AVG(`basePrice`)'],[['Twin',20]],'总60/3=20，不是两distinct价格均25。',ans(10212).replace('AVG(`basePrice`)','AVG(DISTINCT `basePrice`)'),'去重价格错误25。')])

add(10213,'Policy客户FK完整，Start_Date可NULL；取全表最大完整时刻，所有并列最新保单逐条返回。',[
 ('同日不同时刻','用时刻而不只是日期找最新。',{'Customers':[(1,'early'),(2,'late')],'Policies':[(1,1,'T','2024-01-01 01:00:00',None),(2,2,'T','2024-01-01 02:00:00',None)]},['customer_details'],[['late']],'同日02时晚于01时，客户2唯一最新。',ans(10213).replace('`t1`.`start_date` = (SELECT MAX(`start_date`)','DATE(`t1`.`start_date`) = (SELECT MAX(DATE(`start_date`))'),'日期截断使两保单均最新。'),
 ('最新同客户两保单与NULL','同客户多个最新保单返回重复详情。',{'Customers':[(1,'same'),(2,'null')],'Policies':[(1,1,'A','2024-02-01',None),(2,1,'B','2024-02-01',None),(3,2,'A',None,None)]},['customer_details'],[['same'],['same']],'最大Feb1，客户1两保单均匹配；NULL不能等MAX。',ans(10213).replace('SELECT `t2`.`customer_details`','SELECT DISTINCT `t2`.`customer_details`'),'distinct错误只一行。')])

add(10214,'Available_Policies主键唯一，众数类型唯一；选众数后按电话分组，电话号码文本不可数值化。',[
 ('众数按保单数不是电话数','A3保单同电话仍众数超过B2电话。',{'Available_Policies':[(1,'A','001'),(2,'A','001'),(3,'A','001'),(4,'B','002'),(5,'B','003')]},['customer_phone'],[['001']],'A3>B2选A，再同电话001分组只一行。',ans(10214).replace('ORDER BY COUNT(*) DESC','ORDER BY COUNT(DISTINCT Customer_Phone) DESC'),'按不同电话数B2>A1错误。'),
 ('多个电话和重复保单电话','最多类型A有3条两个电话，两电话均返回一次。',{'Available_Policies':[(1,'A','p1'),(2,'A','p1'),(3,'A','p2'),(4,'B','p3')]},['customer_phone'],[['p1'],['p2']],'A3>B1，电话集合p1/p2。',ans(10214).replace(' GROUP BY `customer_phone`',''),'移除电话去重使p1重复。')])

def claim(i,d): return (i,1,d,None,1,1)
def settlement(i,c,a): return (i,c,'2023-12-01',None,1,a,1)
baseclaims={'Customers':[(1,'c')],'Customer_Policies':[(1,1,'T','2023-01-01',None)]}
add(10215,'Claims→Policy→Customer完整FK，Settlements引用claim，最大是记录数非金额，返回Claims日期。',[
 ('小额多次胜过大额一次','claim1两个小额，claim2一次大额。',dict(baseclaims,Claims=[claim(1,'2024-01-01'),claim(2,'2024-02-01')],Settlements=[settlement(1,1,1),settlement(2,1,1),settlement(3,2,100)]),['claim_id','date_claim_made','COUNT(*)'],[[1,'2024-01-01',2]],'claim1两和解记录，claim2一记录，不看金额。',ans(10215).replace('ORDER BY COUNT(*) DESC','ORDER BY SUM(t2.Amount_Settled) DESC'),'金额总和误选claim2。'),
 ('同日期理赔不合并','两个claim同日期各1/2记录仍分别统计。',dict(baseclaims,Claims=[claim(1,'2024-01-01'),claim(2,'2024-01-01')],Settlements=[settlement(1,1,1),settlement(2,2,1),settlement(3,2,1)]),['claim_id','date_claim_made','COUNT(*)'],[[2,'2024-01-01',2]],'同日期claim2两记录唯一最多，日期来自Claims而非settlement的2023。',ans(10215).replace('ORDER BY COUNT(*) DESC','ORDER BY COUNT(*) ASC'),'升序错误claim1。')])

add(10216,'committee复合键唯一且两FK完整；每关联一行，按期刊Theme升序，年龄不是排序依据。',[
 ('主题排序与年龄反向','Alpha先Zulu不依年龄。',{'journal':[(1,'d','Zulu',1),(2,'d','Alpha',1)],'editor':[(1,'Old',90),(2,'Young',20)],'journal_committee':[(1,1,'x'),(2,2,'x')]},['Name','age','Theme'],[['Young',20,'Alpha'],['Old',90,'Zulu']],'Theme Alpha<Zulu，Young先Old。',ans(10216).replace('Theme` ASC','Theme` DESC'),'主题反向。'),
 ('同编辑多个期刊','同一编辑两个主题均保留，孤立编辑排除。',{'journal':[(1,'d','Beta',1),(2,'d','Alpha',1)],'editor':[(1,'E',35),(2,'idle',50)],'journal_committee':[(1,1,'x'),(1,2,'x')]},['Name','age','Theme'],[['E',35,'Alpha'],['E',35,'Beta']],'E有两个委员会关联各一行，Alpha后Beta；idle无记录。',ans(10216).replace('Theme` ASC','Theme` DESC'),'错误Beta先Alpha。')])

def customer(i,n,s): return (i,n,'A',0,0,s,None,'S')
add(10217,'customer键唯一，branch可NULL；全体credit_score平均忽略NULL，严格低于而不是<=。',[
 ('恰好平均排除','0/50/100平均50，只有0入选。',{'customer':[customer(1,'low',0),customer(2,'equal',50),customer(3,'high',100)]},['cust_name'],[['low']],'平均(0+50+100)/3=50；equal等50排除。',ans(10217).replace('`credit_score` <','`credit_score` <='),'误收equal。'),
 ('NULL忽略分母','15/30/NULL平均22.5，只15。',{'customer':[customer(1,'low',15),customer(2,'high',30),customer(3,'null',None)]},['cust_name'],[['low']],'AVG两个非NULL值22.5，NULL自己不满足比较。',ans(10217).replace('AVG(`credit_score`)','AVG(COALESCE(`credit_score`,0))'),'NULL算0平均15，使15不再严格低于均值，错误漏low。')])

def event(i,c): return (i,c,None,None,None,1)
eventsbase={'Organizations':[(1,None,'org')],'Things':[(1,1,'T','S',None)]}
add(10218,'事件键唯一，客户FK和thing→org链完整；复合resident引用NULL合法；至少3事件而非不同thing数量。',[
 ('三次门槛同thing','客户1三次同thing符合，客户2两次不足。',dict(eventsbase,Customers=[(1,'a'),(2,'b')],Customer_Events=[event(1,1),event(2,1),event(3,1),event(4,2),event(5,2)]),['customer_id','customer_details'],[[1,'a']],'1三独立事件、2两事件，门槛3。',ans(10218).replace('COUNT(*) >= 3','COUNT(*) > 3'),'漏恰好3。'),
 ('同详情客户不能合并','两个同详情客户各3/2分别计。',dict(eventsbase,Customers=[(1,'same'),(2,'same')],Customer_Events=[event(1,1),event(2,1),event(3,1),event(4,2),event(5,2)]),['customer_id','customer_details'],[[1,'same']],'1三事件达标，2两不足，同详情不合并。',ans(10218).replace('COUNT(*) >= 3','COUNT(DISTINCT t2.thing_id) >= 3'),'去重同thing错误漏1。')])

add(10219,'Participant_ID唯一，类型非NULL；按所有参与者记录频率，不必有event关联，众数唯一。',[
 ('多类型众数','A3/B2/C1唯一A最多。',{'Participants':[(1,'A','x'),(2,'A','x'),(3,'A','x'),(4,'B','x'),(5,'B','x'),(6,'C','x')]},['participant_type_code'],[['A']],'A3>B2>C1，输出A。',ans(10219).replace('COUNT(*) DESC','COUNT(*) ASC'),'升序选C。'),
 ('详情相同不能去重','A两人同详情仍比B一人更多。',{'Participants':[(1,'A','same'),(2,'A','same'),(3,'B','other')]},['participant_type_code'],[['A']],'两个A的独立ID计2，B计1。',ans(10219).replace('COUNT(*) DESC','COUNT(*) ASC'),'最少频率B错误。')])

add(10220,'Business_Rates和cross_ref键唯一，CrossRef→masterFK完整；每cross_ref独立计，没费率引用不输出。',[
 ('多个引用属于同客户','两cross_ref同master仍两个分组。',{'Customer_Master_Index':[(1,'c')],'CMI_Cross_References':[(1,1,'S'),(2,1,'S'),(3,1,'S')],'Business_Rates':[(1,1),(2,1),(3,2)]},['cmi_cross_ref_id','master_customer_id','COUNT(*)'],[[1,1,2],[2,1,1]],'ref1两费率、ref2一、ref3零不输出，虽同master仍独立。',ans(10220).replace('COUNT(*)','COUNT(DISTINCT t1.cmi_cross_ref_id)'),'ref1两记录被去重为1。'),
 ('同源码不同master','不按source分组，引用各自master。',{'Customer_Master_Index':[(1,'a'),(2,'b')],'CMI_Cross_References':[(1,1,'S'),(2,2,'S')],'Business_Rates':[(1,1),(2,2),(3,2)]},['cmi_cross_ref_id','master_customer_id','COUNT(*)'],[[1,1,1],[2,2,2]],'ref1→master1一条，ref2→master2两条。',ans(10220).replace('COUNT(*)','COUNT(DISTINCT t1.cmi_cross_ref_id)'),'ref2误计1。')])

def machine(i,r): return (i,2000,'C','T','S',0,r)
repairbase={'repair':[(1,'r','date',None)]}
add(10221,'assignment复合键唯一，repair/machine/technician三FK完整；按quality_rank升序并保留同技师多任务。',[
 ('等级数值排序','小rank在前，不按技师姓名。',dict(repairbase,machine=[machine(1,9),machine(2,1)],technician=[(1,'Alpha','T',2000,30),(2,'Zulu','T',2000,30)],repair_assignment=[(1,1,1),(2,1,2)]),['Name'],[['Zulu'],['Alpha']],'机器2rank1先机器1rank9，对应Zulu/Alpha。',ans(10221)+' DESC','反向rank错误。'),
 ('同技师两机器保留','同技师关联两台设备须两结果行。',dict(repairbase,machine=[machine(1,1),machine(2,2)],technician=[(1,'E','T',2000,30)],repair_assignment=[(1,1,1),(1,1,2)]),['Name'],[['E'],['E']],'两个assignment键匹配两机器，E输出两次。',ans(10221).replace('SELECT `t3`.`Name`','SELECT DISTINCT `t3`.`Name`'),'错误去重只一E。')])
emit(out)
