from design_helpers import PROBLEMS,case,problem,emit
out=[]
def ans(pid): return PROBLEMS[pid]['answer_sql']
def add(pid,r,ds,**extra): out.append(problem(pid,r,[case(pid,i+2,*d) for i,d in enumerate(ds)],**extra))

add(300,'log_id唯一，IPv4四段0..255且无前导零；相同IP逐日志计数，计数/IP降序。',[
 ('0与255合法256非法','单0不是前导零，255边界有效。',{'logs':[(1,'0.0.0.0',200),(2,'255.255.255.255',200),(3,'256.1.2.3',200),(4,'01.2.3.4',200),(5,'256.1.2.3',404)]},['ip','invalid_count'],[['256.1.2.3',2],['01.2.3.4',1]],'0/255合法；256两日志不合法数2；01前导零一次。',ans(300).replace('COUNT(*) AS invalid_count','COUNT(DISTINCT ip) AS invalid_count'),'同IP重复日志去重错计1。'),
 ('少段多段排序','三段与五段均非法，四段合法。',{'logs':[(1,'9.8.7',200),(2,'1.2.3.4.5',200),(3,'1.2.3.4',200)]},['ip','invalid_count'],[['9.8.7',1],['1.2.3.4.5',1]],'两异常都1，IP倒序9开头先1开头。',ans(300).replace('invalid_count DESC, ip DESC','invalid_count DESC, ip ASC'),'并列IP排序反向。')])

serial="SELECT product_id,product_name,description FROM products WHERE REGEXP_LIKE(description,'SN[0-9]{4}-[0-9]{4}([^0-9]|$)','c') ORDER BY product_id"
add(301,'产品ID唯一，序列号SN区分大小写，四数字-四数字，末组五位非法；可在描述中间。',[
 ('区分SN大小写','只有大写SN合法，sn和Sn不合法。',{'products':[(1,'a','SN1234-5678'),(2,'b','sn1234-5678'),(3,'c','Sn1234-5678')]},['product_id','product_name','description'],[[1,'a','SN1234-5678']],'1大写SN两组四位，2/3前缀大小写不正确。',ans(301),'原默认排序规则regex不区分大小写，收2/3。'),
 ('数字长度及描述中间','四位组后非数字可，五位组不可。',{'products':[(9,'a','prefix SN0000-0001 suffix'),(2,'b','SN1234-56789'),(3,'c','SN12345-6789'),(4,'d','SN123-5678')]},['product_id','product_name','description'],[[9,'a','prefix SN0000-0001 suffix']],'9合法在中间，其余两组非恰好4位。',serial.replace('([^0-9]|$)',''),'移除末尾数字边界误收2。')],referenceIssue='题目要求SN区分大小写；原REGEXP用默认不区分大小写collation误收sn/Sn。',proposedAnswerSql=serial)

add(303,'员工ID唯一，唯一CEO无环；团队数全部直接间接且不含自己，预算含自己，层级/预算DESC/名升序。',[
 ('三级后代预算','CEO三个后代全部累计，经理包括自己的薪水。',{'Employees':[(1,'ceo',None,100,'X'),(2,'mgr',1,50,'X'),(3,'leaf',2,10,'X'),(4,'peer',1,30,'Y')]},['employee_id','employee_name','level','team_size','budget'],[[1,'ceo',1,3,190],[2,'mgr',2,1,60],[4,'peer',2,0,30],[3,'leaf',3,0,10]],'CEO预算100+50+10+30=190团队3；经理2预算60团队1；其余自己。',ans(303).replace('IFNULL(SUM(Subordinates.salary), 0) + Employees.salary','IFNULL(SUM(Subordinates.salary), 0)'),'漏自身工资预算。'),
 ('同层同预算姓名排序','叶员工0下属，预算自己，同额按名字。',{'Employees':[(1,'CEO',None,10,'X'),(9,'Zed',1,5,'X'),(2,'Amy',1,5,'X')]},['employee_id','employee_name','level','team_size','budget'],[[1,'CEO',1,2,20],[2,'Amy',2,0,5],[9,'Zed',2,0,5]],'CEO预算20团队2；两叶budget5并列Amy先Zed。',ans(303).rsplit('EmployeeHierarchy.employee_name',1)[0]+'EmployeeHierarchy.employee_name DESC','姓名次序反向。')])

add(304,'活动(人,日,类)唯一；从trial到paid均存在用户，按各类活动日记录求平均，cancelled不算。',[
 ('取消不影响两阶段平均','取消0不计入付费平均，paid-only不属于trial转化。',{'UserActivity':[(1,'2023-01-01','free_trial',1),(1,'2023-01-02','free_trial',2),(1,'2023-01-08','paid',9),(1,'2023-01-09','cancelled',0),(2,'2023-01-01','paid',10),(3,'2023-01-01','free_trial',10)]},['user_id','trial_avg_duration','paid_avg_duration'],[[1,1.5,9]],'1 trial(1+2)/2=1.5，paid9，cancelled0排除；2缺trial，3缺paid。',ans(304).replace("activity_type = 'paid'","activity_type IN ('paid','cancelled')"),'把cancelled平均进paid变4.5。'),
 ('两位舍入与零时长','零时长也算活动日，不可排除。',{'UserActivity':[(4,'2023-01-01','free_trial',0),(4,'2023-01-02','free_trial',1),(4,'2023-01-03','free_trial',1),(4,'2023-01-08','paid',1),(4,'2023-01-09','paid',2)]},['user_id','trial_avg_duration','paid_avg_duration'],[[4,.67,1.5]],'trial2/3=.67，paid3/2=1.5。',ans(304).replace("activity_type = 'free_trial'","activity_type = 'free_trial' AND activity_duration>0"),'漏零日均trial1而非.67。')])

pi=[(1,'A',1),(2,'B',2),(3,'C',3)]
add(305,'购买(用户,产品)唯一，产品唯一；不同产品有>=3不同客户共同购买，数量不决定人数；次数DESC产品升序。',[
 ('三客户阈值与数量无关','三人买1/2即返回，1/3两人不足即使数量大。',{'ProductInfo':pi,'ProductPurchases':[(1,1,100),(1,2,1),(1,3,100),(2,1,100),(2,2,1),(2,3,100),(3,1,1),(3,2,1)]},['product1_id','product2_id','product1_category','product2_category','customer_count'],[[1,2,'A','B',3]],'1/2用户1/2/3三人；1/3和2/3仅1/2两人。',ans(305).replace('HAVING COUNT(P1.user_id) >= 3','HAVING COUNT(P1.user_id) >= 2'),'错误纳入两客户对。'),
 ('三产品多对并列','同三客户全买三产品，三个pair各3并列ID排序。',{'ProductInfo':pi,'ProductPurchases':[(u,p,1) for u in [1,2,3] for p in [1,2,3]]},['product1_id','product2_id','product1_category','product2_category','customer_count'],[[1,2,'A','B',3],[1,3,'A','C',3],[2,3,'B','C',3]],'每一pair同3人，全三个pair按1/2,1/3,2/3排序。',ans(305).replace('P1.product_id < P2.product_id','P1.product_id <= P2.product_id'),'多出自己产品对。')])

add(306,'用户商品唯一；先用户类别去重，category1<category2；>=3不同用户，而非商品数或数量。',[
 ('同类别多个商品不增人数','同一用户两A商品仅一类别。',{'ProductInfo':[(1,'A',1),(2,'A',2),(3,'B',3)],'ProductPurchases':[(1,1,1),(1,2,1),(1,3,1),(2,1,1),(2,3,1),(3,2,1),(3,3,1)]},['category1','category2','customer_count'],[['A','B',3]],'用户1虽然两A仍一次A/B；1/2/3共3。',ans(306).replace('SELECT DISTINCT','SELECT').replace('COUNT(DISTINCT user_id)','COUNT(user_id)'),'同类别重复导致计4。'),
 ('两客户不足三及字典序','A/B两人不报，A/C三人报告。',{'ProductInfo':pi,'ProductPurchases':[(1,1,1),(1,2,1),(1,3,1),(2,1,1),(2,2,1),(2,3,1),(3,1,1),(3,3,1)]},['category1','category2','customer_count'],[['A','C',3]],'A/C1/2/3三人；A/B和B/C仅1/2两人。',ans(306).replace('customer_count >= 3','customer_count >= 2'),'错误加两客户类别对。')])

add(308,'书和借阅ID唯一；只有未还return_date NULL算当前，全副本借出且有借出才返；次数DESC/title升序。',[
 ('归还不能占副本','书1总2只1未还有库存，书2总1唯一未还缺库存。',{'library_books':[(1,'B','a','g',2000,2),(2,'A','a','g',2000,1)],'borrowing_records':[(1,1,'x','2024-01-01',None),(2,1,'y','2023-01-01','2023-01-02'),(3,2,'z','2024-01-01',None)]},['book_id','title','author','genre','publication_year','current_borrowers'],[[2,'A','a','g',2000,1]],'1当前1<副本2，2当前1=副本1。',ans(308).replace('WHERE br.return_date IS NULL','WHERE 1=1'),'归还也计使书1错误无可用。'),
 ('人数并列按题名','两本各1人全借出，题名排序。',{'library_books':[(9,'Zed','a','g',2000,1),(2,'Alpha','a','g',2000,1)],'borrowing_records':[(1,9,'x','2024-01-01',None),(2,2,'y','2024-01-01',None)]},['book_id','title','author','genre','publication_year','current_borrowers'],[[2,'Alpha','a','g',2000,1],[9,'Zed','a','g',2000,1]],'两本current1并列，Alpha先Zed。',ans(308).replace('lb.title ASC','lb.title DESC'),'并列题名排序相反。')])

add(310,'测试ID唯一，必须首次阳性之后日期阴性；更早/同日阴性不算，取之后首次阴性日差。',[
 ('早阴性和同日阴性排除','只严格晚于首次阳性的阴性算康复。',{'patients':[(1,'A',20),(2,'B',30)],'covid_tests':[(1,1,'2023-01-01','Negative'),(2,1,'2023-01-02','Positive'),(3,1,'2023-01-02','Negative'),(4,1,'2023-01-05','Negative'),(5,2,'2023-01-01','Positive')]},['patient_id','patient_name','age','recovery_time'],[[1,'A',20,3]],'1首次阳性Jan2，之后首次阴性Jan5差3；更早/同日无效，2无阴性排除。',ans(310).replace('ct.test_date > fp.first_positive_date','ct.test_date >= fp.first_positive_date'),'同日阴性误算康复0。'),
 ('多个阳性阴性取首次','起点首次阳性非最近，终点之后首次阴性。',{'patients':[(1,'Zed',20),(2,'Amy',30)],'covid_tests':[(1,1,'2023-01-01','Positive'),(2,1,'2023-01-02','Positive'),(3,1,'2023-01-04','Negative'),(4,1,'2023-01-06','Negative'),(5,2,'2023-01-01','Positive'),(6,2,'2023-01-04','Negative')]},['patient_id','patient_name','age','recovery_time'],[[2,'Amy',30,3],[1,'Zed',20,3]],'两人首次阳Jan1后首阴Jan4均3天，Amy名字先。',ans(310).replace('MIN(test_date) AS first_positive_date','MAX(test_date) AS first_positive_date'),'1取第二次阳性Jan2错误2天。')])

add(311,'司机/行程ID唯一，燃料正；按每次distance/fuel平均，1..6与7..12且两半年均有，严格提升并保留2位。',[
 ('六月七月等界及不提升','June归上半年July归下，相等效率不返回。',{'drivers':[(1,'A'),(2,'B'),(3,'C')],'trips':[(1,1,'2023-06-30',10,1),(2,1,'2023-07-01',20,1),(3,2,'2023-01-01',10,1),(4,2,'2023-12-31',10,1),(5,3,'2023-07-01',100,1)]},['driver_id','driver_name','first_half_avg','second_half_avg','efficiency_improvement'],[[1,'A',10,20,10]],'1上10下20升10；2上/下10无升；3只有下半年排除。',ans(311).replace('second_half_avg > first_half_avg','second_half_avg >= first_half_avg'),'错误收等效率2。'),
 ('比率平均而非总比率','上两行效率10/20均15，不按总distance/fuel=19。',{'drivers':[(1,'A')],'trips':[(1,1,'2023-01-01',10,1),(2,1,'2023-02-01',180,9),(3,1,'2023-07-01',16,1)]},['driver_id','driver_name','first_half_avg','second_half_avg','efficiency_improvement'],[[1,'A',15,16,1]],'上(10+20)/2=15，下16，升1。',ans(311).replace('AVG(CASE WHEN MONTH(t.trip_date) BETWEEN 1 AND 6 THEN t.distance_km / t.fuel_consumed END)','SUM(CASE WHEN MONTH(t.trip_date) BETWEEN 1 AND 6 THEN t.distance_km END)/SUM(CASE WHEN MONTH(t.trip_date) BETWEEN 1 AND 6 THEN t.fuel_consumed END)'),'总比率190/10=19使不提升错误漏1。')])

add(312,'会议ID唯一，每周周一到周日；合计>20才密集，至少两周，次数DESC/name升序；schema时长decimal4,2。',[
 ('20小时等界与21小时','两周分别20与21只有1密集周不足2。',{'employees':[(1,'A','D'),(2,'B','D')],'meetings':[(1,1,'2023-06-05','Team',20),(2,1,'2023-06-12','Team',21),(3,2,'2023-06-05','Team',21),(4,2,'2023-06-12','Team',21)]},['employee_id','employee_name','department','meeting_heavy_weeks'],[[2,'B','D',2]],'1只有Jun12周21密集不足2；2两周21符合2。',ans(312).replace('weekly_hours > 20','weekly_hours >= 20'),'错误把20算密集收1。'),
 ('周日周一切分与年边界','Dec31周日与Jan1周一是不同周，各21小时。',{'employees':[(1,'Zed','D'),(2,'Amy','D')],'meetings':[(1,1,'2023-12-31','Team',21),(2,1,'2024-01-01','Client',21),(3,2,'2023-12-30','Team',10),(4,2,'2023-12-31','Client',11),(5,2,'2024-01-01','Team',21)]},['employee_id','employee_name','department','meeting_heavy_weeks'],[[2,'Amy','D',2],[1,'Zed','D',2]],'Zed两周各21；Amy旧周10+11=21新周21，2周；同2按Amy先。',ans(312).replace('e.employee_name ASC','e.employee_name DESC'),'并列姓名排序相反。')])
emit(out)
