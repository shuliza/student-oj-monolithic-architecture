from design_helpers import PROBLEMS,case,problem,days,emit
out=[]
def add(pid,review,ds,**extra): out.append(problem(pid,review,[case(pid,i+2,*d) for i,d in enumerate(ds)],**extra))

weather="SELECT c.country_name,CASE WHEN AVG(w.weather_state)<=15 THEN 'Cold' WHEN AVG(w.weather_state)>=25 THEN 'Hot' ELSE 'Warm' END weather_type FROM Countries c JOIN Weather w USING(country_id) WHERE day BETWEEN '2019-11-01' AND '2019-11-30' GROUP BY c.country_id,c.country_name"
add(89,'country_id唯一且(country_id,day)唯一；只保留2019Nov有记录国家；country_name未声明唯一。',[
 ('精确冷热阈值及月界','15属于Cold，25属于Hot，区间含Nov1/30，排除Oct/Dec。',{'Countries':[(1,'C'),(2,'H'),(3,'W'),(4,'Absent')],'Weather':[(1,14,'2019-11-01'),(1,16,'2019-11-30'),(2,24,'2019-11-01'),(2,26,'2019-11-30'),(3,16,'2019-11-10'),(1,100,'2019-10-31'),(4,1,'2019-12-01')]},['country_name','weather_type'],[['C','Cold'],['H','Hot'],['W','Warm']],'C均15；H均25；W16；Absent只有Dec记录。',weather.replace('<=15','<15').replace('>=25','>25'),'误用严格边界会将C/H错分为Warm。'),
 ('同名国家分别分类','同名不能导致独立国家天气混合。',{'Countries':[(1,'Same'),(2,'Same')],'Weather':[(1,10,'2019-11-01'),(2,30,'2019-11-01')]},['country_name','weather_type'],[['Same','Cold'],['Same','Hot']],'国家1均10 Cold、国家2均30 Hot，输出同名两行。',PROBLEMS[89]['answer_sql'],'原答案按名称分组得到平均20 Warm一行。')],referenceIssue='原答案GROUP BY country_name合并不同ID同名国家；题目只规定country_id唯一。',proposedAnswerSql=weather)

add(90,'employee_id唯一；每名员工仅属于一个team_id，团队编号不代表大小。',[
 ('单人组与多人组','每名员工都要输出，不按team_id只返回一行。',{'Employee':[(50,1),(1,9),(20,9),(30,9)]},['employee_id','team_size'],[[50,1],[1,3],[20,3],[30,3]],'team1一人50；team9三人1/20/30，分别输出3。','SELECT employee_id,COUNT(*) team_size FROM Employee GROUP BY team_id','分组丢掉团队9两名员工。'),
 ('不同团队相同大小','相同团队大小不能合并，窗口分区按团队而非员工ID。',{'Employee':[(4,20),(1,20),(3,30),(2,30)]},['employee_id','team_size'],[[4,2],[1,2],[3,2],[2,2]],'team20与30各2，每个员工team_size均2。',PROBLEMS[90]['answer_sql'].replace('PARTITION BY team_id','PARTITION BY employee_id'),'按员工ID分区错误全部1。')])

add(91,'(gender,day)唯一；gender为F/M，分数非负；按性别独立累计并跨年，不要求每日都有比赛。',[
 ('两个性别独立跨年累计','相同日期男女性别分数不能混合，输入乱序。',{'Scores':[('b','M','2020-01-01',3),('a','F','2019-12-31',2),('c','F','2020-01-01',5),('d','M','2019-12-31',10)]},['gender','day','total'],[['F','2019-12-31',2],['F','2020-01-01',7],['M','2019-12-31',10],['M','2020-01-01',13]],'F累积2,7；M10,13；性别F先M，日期升序。',PROBLEMS[91]['answer_sql'].replace('PARTITION BY gender','PARTITION BY YEAR(day),gender'),'跨年重置累计会把FJan1写5、MJan1写3。'),
 ('零分与日期间隔','无比赛日期不补行，但已有累计延续。',{'Scores':[('a','F','2020-01-01',5),('b','F','2020-01-10',0),('c','F','2020-02-01',2)]},['gender','day','total'],[['F','2020-01-01',5],['F','2020-01-10',5],['F','2020-02-01',7]],'零分日累计仍5，Feb1加2为7。','SELECT gender,day,score_points total FROM Scores ORDER BY gender,day','只显示当日分数遗漏累计。')])

a92=PROBLEMS[92]['answer_sql']+' ORDER BY visited_on'
add(92,'(customer_id,visited_on)唯一，每天至少一顾客；窗口是7个日历日而非7条交易，平均除7。',[
 ('同日多客户且八天窗口','每日先汇总，两次窗口要移除首日金额。',{'Customer':[(1,'A','2020-01-01',10),(2,'B','2020-01-01',20)]+[(1,'A',d[0],10) for d in days('2020-01-02','2020-01-08')]},['visited_on','amount','average_amount'],[['2020-01-07',90,12.86],['2020-01-08',70,10]],'Jan7为首日30+六日10=90，90/7=12.86；Jan8七日各10=70。',a92.replace('SUM(Customer.amount) / 7','AVG(Customer.amount)'),'按交易条数平均会首窗90/8=11.25。'),
 ('不足七天没有完整窗口','六天每天有顾客但不能输出不完整七日均值。',{'Customer':[(1,'A',d[0],100) for d in days('2020-02-01','2020-02-06')]},['visited_on','amount','average_amount'],[],'仅6个日期，没有达到首日+6天，所以零行。',a92.replace('INTERVAL 6 DAY','INTERVAL 5 DAY'),'错误允许六天窗口，输出Feb6。')],referenceIssue='原参考缺少题目要求visited_on升序ORDER BY。',proposedAnswerSql=a92)

add(93,'(ad_id,user_id)唯一，行为为Clicked/Viewed/Ignored；CTR分母仅点击+浏览，无有效行为返回0。',[
 ('Ignored不进入分母并同分排序','广告1/2均50%，Ignored量不同不改变比例。',{'Ads':[(2,1,'Clicked'),(2,2,'Viewed'),(1,1,'Clicked'),(1,2,'Viewed'),(1,3,'Ignored'),(1,4,'Ignored')]},['ad_id','ctr'],[[1,50],[2,50]],'各1点击1浏览=50%，按id1,2排序。',PROBLEMS[93]['answer_sql'].replace("(SUM(action = 'Clicked') + SUM(action = 'Viewed'))",'COUNT(*)'),'Ignored加分母使ad1降25%。'),
 ('全Ignored与全Viewed','两种零点击广告均CTR0且按id排序，除0须默认0。',{'Ads':[(9,1,'Ignored'),(3,1,'Viewed'),(3,2,'Viewed')]},['ad_id','ctr'],[[3,0],[9,0]],'ad3点击0浏览2得0，ad9有效分母0约定0。',"SELECT ad_id,ROUND(SUM(action='Clicked')*100/SUM(action!='Ignored'),2) ctr FROM Ads GROUP BY ad_id ORDER BY ctr DESC,ad_id",'分母0不处理使ad9为NULL。')])

add(94,'产品ID唯一、订单可重复、订单产品存在；2020Feb为闰年，至少100包含恰好100，名称未要求唯一。',[
 ('闰日与阈值100','Feb29必须包含，Mar1和Jan31排除。',{'Products':[(1,'Exact','X'),(2,'Below','X')],'Orders':[(1,'2020-02-29',100),(1,'2020-03-01',999),(2,'2020-02-01',99),(2,'2020-01-31',999)]},['product_name','unit'],[['Exact',100]],'产品1二月100刚达标；产品2二月99不足。',PROBLEMS[94]['answer_sql'].replace('>= 100','> 100'),'遗漏恰好100产品。'),
 ('重复订单与同名产品','每条重复订单都算，独立产品不按名称合并。',{'Products':[(1,'Same','X'),(2,'Same','X')],'Orders':[(1,'2020-02-01',60),(1,'2020-02-01',60),(2,'2020-02-02',100)]},['product_name','unit'],[['Same',120],['Same',100]],'产品1两笔60合120；产品2为100，输出同名两行。',PROBLEMS[94]['answer_sql'].replace('GROUP BY product_id','GROUP BY product_name'),'合并为Same220一行。')])

add(95,'访问(user_id,visit_date)唯一，交易可重复且都对应有效访问；输出0至单次访问最大次数完整直方图。',[
 ('中间次数桶无访问仍输出0','重复交易行逐笔计数，填补次数1、2零桶。',{'Visits':[(1,'2020-01-01'),(2,'2020-01-01')],'Transactions':[(1,'2020-01-01',10),(1,'2020-01-01',10),(1,'2020-01-01',10)]},['transactions_count','visits_count'],[[0,1],[1,0],[2,0],[3,1]],'用户1访问交易3次，用户2交易0次；0/3桶各1，1/2桶0。',"SELECT n transactions_count,COUNT(*) visits_count FROM (SELECT v.user_id,v.visit_date,COUNT(t.transaction_date) n FROM Visits v LEFT JOIN Transactions t ON v.user_id=t.user_id AND v.visit_date=t.transaction_date GROUP BY v.user_id,v.visit_date) x GROUP BY n ORDER BY n",'只按存在次数分组，漏1/2零桶。'),
 ('所有访问均零交易','Transactions为空仍需0桶和访问数量。',{'Visits':[(1,'2020-02-01'),(1,'2020-02-02'),(2,'2020-02-01')]},['transactions_count','visits_count'],[[0,3]],'三个访问各0交易，唯一桶0的visits_count3。',PROBLEMS[95]['answer_sql'].replace('LEFT JOIN Transactions','INNER JOIN Transactions'),'空交易内连接丢掉全部访问。')])

add(96,'movie_id/title与user_id/name唯一；评分复合键唯一；两输出分别按字典序破平，不可跨用户电影类别去重。',[
 ('用户名与电影名相同的两个结果','两个结果文本都Same，UNION ALL须保留两行。',{'Movies':[(1,'Same')],'Users':[(1,'Same')],'MovieRating':[(1,1,5,'2020-02-29')]},['results'],[['Same'],['Same']],'唯一用户Same和唯一二月电影Same，两个类别各输出一行同文本。',PROBLEMS[96]['answer_sql'].replace('UNION ALL','UNION'),'UNION去重错误只剩一行。'),
 ('评分次数并列和二月平均并列','用户全期评分数量并列取Alpha，二月电影均4分取AlphaMovie，外月高分不影响。',{'Movies':[(1,'ZuluMovie'),(2,'AlphaMovie'),(3,'Outside')],'Users':[(1,'Zulu'),(2,'Alpha')],'MovieRating':[(1,1,3,'2020-02-01'),(1,2,5,'2020-02-29'),(2,1,4,'2020-02-02'),(2,2,4,'2020-02-03'),(3,1,5,'2020-01-01'),(3,2,5,'2020-03-01')]},['results'],[['Alpha'],['AlphaMovie']],'两用户各3评分取Alpha；电影1/2二月各平均4取AlphaMovie；Outside二月无评分。',PROBLEMS[96]['answer_sql'].replace('Users.name\n  LIMIT','Users.name DESC\n  LIMIT').replace('Movies.title\n  LIMIT','Movies.title DESC\n  LIMIT'),'破平字典序反向选Zulu和ZuluMovie。')])

add(97,'院系/学生ID唯一，失效department_id允许不存在；不引入NULL院系业务歧义，姓名可重复。',[
 ('同名有效与失效学生','按院系ID而非学生/院系名称识别，重复学生姓名保留。',{'Departments':[(1,'Same')],'Students':[(1,'Same',1),(2,'Same',99),(3,'Same',98)]},['id','name'],[[2,'Same'],[3,'Same']],'学生1院系1有效；2/3院系99/98不存在各输出Same。',PROBLEMS[97]['answer_sql'].replace('SELECT\n  Students.id,\n  Students.name','SELECT DISTINCT\n  Students.name'),'姓名去重并去掉ID不符输出要求。'),
 ('院系表为空','所有学生都无有效院系，空表不应丢失学生。',{'Students':[(9,'A',1),(2,'B',2)]},['id','name'],[[9,'A'],[2,'B']],'不存在任何院系，两名学生均输出。',PROBLEMS[97]['answer_sql'].replace('LEFT JOIN Departments','INNER JOIN Departments'),'内连接空院系返回零行。')])

add(98,'朋友id唯一，Activities每个活动都至少有人；测试所有活动并列及多组极值，名称使用唯一避免活动同名歧义。',[
 ('所有活动人数并列','同时最多最少的全部活动都应排除。',{'Activities':[(1,'A'),(2,'B'),(3,'C')],'Friends':[(1,'p','A'),(2,'q','B'),(3,'r','C')]},['activity'],[],'各活动1人，全部同属最大与最小，无中间活动。',PROBLEMS[98]['answer_sql'].replace('rank_asc > 1 AND rank_desc > 1','rank_asc > 1 OR rank_desc > 1'),'此OR仍为空；用>=边界探针。'),
 ('多个最小最大组与单个中间组','所有并列极值都需排除，不能只排除一个最大一个最小。',{'Activities':[(1,'MinA'),(2,'MinB'),(3,'Mid'),(4,'MaxA'),(5,'MaxB')],'Friends':[(1,'p1','MinA'),(2,'p2','MinB'),(3,'p3','Mid'),(4,'p4','Mid'),(5,'p5','MaxA'),(6,'p6','MaxA'),(7,'p7','MaxA'),(8,'p8','MaxB'),(9,'p9','MaxB'),(10,'p10','MaxB')]},['activity'],[['Mid']],'MinA/MinB1，Mid2，MaxA/MaxB3，唯一中间Mid。',PROBLEMS[98]['answer_sql'].replace('rank_asc > 1 AND rank_desc > 1','rank_asc > 1 OR rank_desc > 1'),'OR保留人数最大和最小组。')])
out[-1]['cases'][0]['wrongSql']=PROBLEMS[98]['answer_sql'].replace('rank_asc > 1 AND rank_desc > 1','rank_asc >= 1 AND rank_desc >= 1')
out[-1]['cases'][0]['whyWrong']='>=1允许排名1的全部并列极值进入结果。'

a99="SELECT i.invoice_id,c.customer_name,i.price,COUNT(ct.user_id) contacts_cnt,SUM(CASE WHEN EXISTS(SELECT 1 FROM Customers x WHERE x.email=ct.contact_email) THEN 1 ELSE 0 END) trusted_contacts_cnt FROM Invoices i JOIN Customers c ON i.user_id=c.customer_id LEFT JOIN Contacts ct ON ct.user_id=c.customer_id GROUP BY i.invoice_id,c.customer_name,i.price ORDER BY i.invoice_id"
add(99,'客户id唯一但email没有唯一约束；联系人(user_id,email)唯一；发票id唯一；可信判断email存在性而非匹配客户数量。',[
 ('多个发票共享联系人统计','同客户两张发票需相同联系人计数，空联系人客户为0。',{'Customers':[(1,'A','a@x'),(2,'B','b@x'),(3,'C','c@x')],'Contacts':[(1,'B','b@x'),(1,'Outside','z@x')],'Invoices':[(9,20,1),(1,10,1),(2,30,3)]},['invoice_id','customer_name','price','contacts_cnt','trusted_contacts_cnt'],[[1,'A',10,2,1],[2,'C',30,0,0],[9,'A',20,2,1]],'A有2联系人其中B可信1，每张发票相同2/1；C0/0，发票排序1/2/9。',a99.replace('COUNT(ct.user_id)','COUNT(*)'),'C空联系人保留行被计1。'),
 ('顾客电子邮件重复时联系人只计一次','同一联系人邮件存在于两名客户，可信仍只有该一个联系人。',{'Customers':[(1,'A','a@x'),(2,'B','shared@x'),(3,'C','shared@x')],'Contacts':[(1,'Known','shared@x'),(1,'Outside','z@x')],'Invoices':[(1,10,1)]},['invoice_id','customer_name','price','contacts_cnt','trusted_contacts_cnt'],[[1,'A',10,2,1]],'A两位联系人；shared邮件虽然匹配B/C两个账户只是一位可信联系人，2/1。',PROBLEMS[99]['answer_sql'],'原左连接匹配重复邮件放大行，错误3联系人、2可信。')],referenceIssue='Customers.email未声明唯一，原连接按匹配客户行数计联系人，存在重复邮件会重复计数；改为EXISTS。',proposedAnswerSql=a99)

add(101,'Employees.id唯一，EmployeeUNI组合键唯一；无标识员工为NULL，名称可重复，标识与员工ID不同。',[
 ('映射表完全为空且同名员工','每名员工保留，包括重复姓名两行。',{'Employees':[(1,'Same'),(2,'Same')]},['unique_id','name'],[[None,'Same'],[None,'Same']],'两员工均无映射，各返回NULL Same，不去重。',PROBLEMS[101]['answer_sql'].replace('LEFT JOIN','INNER JOIN'),'空映射内连接丢所有员工。'),
 ('唯一标识与ID错位','必须按EmployeeUNI.id连接，不用unique_id连接员工ID。',{'Employees':[(1,'A'),(2,'B'),(3,'C')],'EmployeeUNI':[(1,2),(2,99)]},['unique_id','name'],[[2,'A'],[99,'B'],[None,'C']],'A映射2、B映射99、C无映射NULL。','SELECT u.unique_id,e.name FROM Employees e LEFT JOIN EmployeeUNI u ON e.id=u.unique_id','误用unique_id连接，映射到错误员工。')])

add(102,'Sales.product_id唯一，一产品一个连续含首尾销售期；范围2018至2020，2020闰年；日销售非负。',[
 ('跨年仅两日与闰年完整年','包含起止日，2020全366天。',{'Product':[(1,'Boundary'),(2,'Leap')],'Sales':[(1,'2019-12-31','2020-01-01',10),(2,'2020-01-01','2020-12-31',2)]},['product_id','product_name','report_year','total_amount'],[[1,'Boundary','2019',10],[1,'Boundary','2020',10],[2,'Leap','2020',732]],'产品1每年一天×10；产品2闰年366天×2=732。',PROBLEMS[102]['answer_sql'].replace(') + 1',')'),'漏含尾日，使单日分段0，闰年少2。'),
 ('单日零销售与跨三年','每年有销售期就输出，即金额0不能忽略；2018/2019非闰年各365。',{'Product':[(3,'Zero'),(1,'Three')],'Sales':[(3,'2018-06-01','2018-06-01',0),(1,'2018-12-31','2020-01-01',1)]},['product_id','product_name','report_year','total_amount'],[[1,'Three','2018',1],[1,'Three','2019',365],[1,'Three','2020',1],[3,'Zero','2018',0]],'Three2018末日1、2019全年365、2020首日1；Zero合法单日销售金额0。',PROBLEMS[102]['answer_sql'].replace('FROM Sales','FROM (SELECT * FROM Sales WHERE average_daily_sales>0) Sales'),'按正额过滤遗漏Zero行。')])

add(103,'(stock_name,operation_day)唯一，Buy后均有Sell，Sell前均有Buy；交易多轮完整，价格非负。',[
 ('收益损失和打平多股票','不同股票独立净额，可负可零。',{'Stocks':[('Gain','Buy',1,10),('Gain','Sell',2,20),('Loss','Buy',1,30),('Loss','Sell',2,10),('Flat','Buy',1,5),('Flat','Sell',2,5)]},['stock_name','capital_gain_loss'],[['Gain',10],['Loss',-20],['Flat',0]],'Gain20-10=10，Loss10-30=-20，Flat5-5=0。',PROBLEMS[103]['answer_sql'].replace("IF(operation = 'Buy', -price, price)",'price'),'忽略买入负号，错误求所有价格总和。'),
 ('重复价格多轮买卖不能去重','两轮相同买入卖出均计一次净收益。',{'Stocks':[('Repeat','Buy',1,10),('Repeat','Sell',2,15),('Repeat','Buy',3,10),('Repeat','Sell',4,15),('Repeat','Buy',5,100),('Repeat','Sell',6,50)]},['stock_name','capital_gain_loss'],[['Repeat',-40]],'5+5-50=-40；两轮重复价格仍独立交易。',PROBLEMS[103]['answer_sql'].replace('SUM(IF','SUM(DISTINCT IF'),'去重重复价格导致5-50=-45。')])

a104=PROBLEMS[104]['answer_sql']+' ORDER BY customer_id'
add(104,'顾客id/订单id唯一，重复购买同产品允许；A/B必须均存在，任何一次C都排除，同名顾客分开。',[
 ('重复A和其他产品不影响资格','A/B均有且无C即可，不能要求恰好一笔A。',{'Customers':[(2,'Good'),(1,'Bad')],'Orders':[(1,2,'A'),(2,2,'A'),(3,2,'B'),(4,2,'D'),(5,1,'A'),(6,1,'B'),(7,1,'C')]},['customer_id','customer_name'],[[2,'Good']],'Good买A两次/B一次/D一次无C符合；Bad有C排除。',a104.replace("SUM(Orders.product_name = 'A') > 0","SUM(Orders.product_name = 'A') = 1"),'要求A恰好一笔错误排除Good。'),
 ('同名不同客户且结果ID排序','两名Same都合格必须保留两行按ID，OnlyA不合格。',{'Customers':[(9,'Same'),(1,'Same'),(2,'OnlyA')],'Orders':[(1,9,'A'),(2,9,'B'),(3,1,'B'),(4,1,'A'),(5,2,'A')]},['customer_id','customer_name'],[[1,'Same'],[9,'Same']],'客户1/9各有A和B无C，排序1再9；2仅A排除。',a104.replace('GROUP BY 1','GROUP BY customer_name'),'同名客户聚合成一行。')],referenceIssue='题目明确customer_id排序，原答案无ORDER BY。',proposedAnswerSql=a104)
emit(out)
