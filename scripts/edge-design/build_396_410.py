"""Hand-designed cases for inventory 395:410; lawful FK data and independent outputs."""
from build_381_395 import c
from design_helpers import PROBLEMS, emit

entries=[]
def add(pid,review,cases):
    entries.append(dict(problemId=pid,title=PROBLEMS[pid]['title'],constraintsReview=review,cases=cases))

add(10117,'每个会员只有一条注册记录；Register_Year是TEXT但按2016数值比较，使用规范年份字符串。唯一最多分店避免并列歧义。',[
 c(10117,2,'只统计2016年','忽略年份会被其他年份注册数误导',
   {'member':('Member_ID',[(1,),(2,),(3,),(4,),(5,)]),'branch':('Branch_ID,Name,Open_year',[(1,'Old','1990'),(2,'Current','2000')]),'membership_register_branch':('Member_ID,Branch_ID,Register_Year',[(1,1,'2015'),(2,1,'2015'),(3,1,'2017'),(4,2,'2016'),(5,2,'2016')])},
   ['name','open_year'],[['Current','2000']],'Old没有2016记录，Current2条；按全年度错误选Old3条。',PROBLEMS[10117]['answer_sql'].replace('WHERE `t1`.`register_year` = 2016 ','')),
 c(10117,3,'同名不同开业年份','分组不能漏掉开业年',
   {'member':('Member_ID',[(i,) for i in range(1,8)]),'branch':('Branch_ID,Name,Open_year',[(1,'Shared','1990'),(2,'Shared','2000'),(3,'Winner','2020')]),'membership_register_branch':('Member_ID,Branch_ID,Register_Year',[(1,1,'2016'),(2,1,'2016'),(3,2,'2016'),(4,2,'2016'),(5,3,'2016'),(6,3,'2016'),(7,3,'2016')])},
   ['name','open_year'],[['Winner','2020']],'Shared两种开业年份各2，Winner3唯一最高；按名称合并Shared4会选错。',PROBLEMS[10117]['answer_sql'].replace('GROUP BY `t2`.`name`, `t2`.`open_year`','GROUP BY t2.name'))])

add(10118,'题意按姓名合并同名歌手；SUM忽略NULL，全部NULL结果NULL，内连接不包含无歌曲者。',[
 c(10118,2,'同名歌手销售合并','按歌手ID分组违背姓名分组口径',
   {'singer':('Singer_ID,Name',[(1,'Shared'),(2,'Shared'),(3,'Unused')]),'song':('Song_ID,Singer_ID,Sales',[(1,1,10),(2,1,0),(3,2,20)])},
   ['Name','SUM(`t2`.`Sales`)'],[['Shared',30]],'Shared两歌手销售10+0+20=30；Unused无歌不返回。',PROBLEMS[10118]['answer_sql'].replace('GROUP BY `t1`.`Name`','GROUP BY t1.Singer_ID,t1.Name')),
 c(10118,3,'未知销量不能当零','全部未知销量SUM为NULL不是0',
   {'singer':('Singer_ID,Name',[(10,'Unknown'),(11,'Mixed')]),'song':('Song_ID,Singer_ID,Sales',[(1,10,None),(2,10,None),(3,11,None),(4,11,5)])},
   ['Name','SUM(`t2`.`Sales`)'],[['Unknown',None],['Mixed',5]],'Unknown两个NULL无已知加数故NULL；Mixed忽略NULL得到5。',PROBLEMS[10118]['answer_sql'].replace('SUM(`t2`.`Sales`)','SUM(COALESCE(t2.Sales,0))'))])

add(10119,'CHECKING.balance非NULL但可0/负数；平均只基于CHECKING，不是SAVINGS或所有账户；姓名不去重。',[
 c(10119,2,'余额等于平均不入选','严格小于不能用<=',{'ACCOUNTS':('custid,name',[(1,'Low'),(2,'Equal'),(3,'High'),(4,'NoChecking')]),'CHECKING':('custid,balance',[(1,0),(2,100),(3,200)])},
   ['name'],[['Low']],'checking平均100，0入选、100不入选；无checking账户不参与。',PROBLEMS[10119]['answer_sql'].replace('< (','<= (')),
 c(10119,3,'重名低余额账户与储蓄隔离','DISTINCT姓名会错误丢行',{'ACCOUNTS':('custid,name',[(10,'Shared'),(11,'Shared'),(12,'High')]),'CHECKING':('custid,balance',[(10,-10),(11,0),(12,40)]),'SAVINGS':('custid,balance',[(10,1000),(11,1000),(12,1000)])},
   ['name'],[['Shared'],['Shared']],'checking平均10，-10与0两个重名账户均小于平均；储蓄余额无关。',PROBLEMS[10119]['answer_sql'].replace('SELECT `t1`.`name`','SELECT DISTINCT `t1`.`name`',1))])

add(10120,'College.enr允许NULL，数值不超过NUMERIC(5,0)，最多学院唯一；Tryout按pID,cName复合主键。',[
 c(10120,2,'按在校生人数选学院','不能按名称取首个学院',{'College':('cName,enr',[('Alpha',10),('Zulu',900),('Unknown',None)]),'Player':('pID,pName',[(1,'Wrong'),(2,'Right')]),'Tryout':('pID,cName',[(1,'Alpha'),(2,'Zulu')])},
   ['pName'],[['Right']],'Zulu900是唯一最大，Alpha10；NULL不超过900。',PROBLEMS[10120]['answer_sql'].replace('ORDER BY `enr` DESC','ORDER BY cName')),
 c(10120,3,'重复球员名字保留','不同ID同名试训球员均返回',{'College':('cName,enr',[('Big',99999),('Small',1)]),'Player':('pID,pName',[(10,'Shared'),(11,'Shared'),(12,'Other')]),'Tryout':('pID,cName',[(10,'Big'),(11,'Big'),(10,'Small'),(12,'Small')])},
   ['pName'],[['Shared'],['Shared']],'Big最大，两名Shared均在Big试训，Small中的另一试训记录不返回。',PROBLEMS[10120]['answer_sql'].replace('SELECT `t2`.`pName`','SELECT DISTINCT `t2`.`pName`',1))])

add(10121,'不超过5包含5；NULL竞赛类型允许，COUNT(*)不忽略未知类型记录。',[
 c(10121,2,'五条边界六条超限','<5漏掉恰好5条类型',{'competition':('Competition_ID,Competition_type',[(i,'Five') for i in range(1,6)]+[(i,'Six') for i in range(6,12)]+[(12,'One')])},
   ['Competition_type'],[['Five'],['One']],'Five5入选、Six6排除、One1入选。',PROBLEMS[10121]['answer_sql'].replace('<= 5','< 5')),
 c(10121,3,'六条NULL竞赛类型超限','COUNT(type)=0会错误放入NULL组',{'competition':('Competition_ID,Competition_type',[(i,None) for i in range(1,7)]+[(7,'Known')])},
   ['Competition_type'],[['Known']],'NULL组6条超过5；Known1条入选。',PROBLEMS[10121]['answer_sql'].replace('COUNT(*)','COUNT(Competition_type)'))])

add(10122,'降水是REAL可NULL，最大值筛选而非平均，严格>50。weekly_weather日期字符串复合PK唯一。',[
 c(10122,2,'50与50.5边界','>=50会错误包括正好50的站',{'station':('id,local_authority',[(1,'Exact'),(2,'Above'),(3,'Absent')]),'weekly_weather':('station_id,day_of_week,precipitation',[(1,'Mon',50),(1,'Tue',None),(2,'Mon',50.5),(2,'Tue',0)])},
   ['id','local_authority'],[[2,'Above']],'站1max50不达标；站2max50.5达标；无天气站3不连接。',PROBLEMS[10122]['answer_sql'].replace('> 50','>= 50')),
 c(10122,3,'最大值不是平均降水','AVG或SUM不能代替MAX',{'station':('id,local_authority',[(10,'Shared'),(11,'Shared'),(12,None)]),'weekly_weather':('station_id,day_of_week,precipitation',[(10,'Mon',100),(10,'Tue',0),(11,'Mon',30),(11,'Tue',30),(12,'Mon',None)])},
   ['id','local_authority'],[[10,'Shared']],'10max100但avg50，必须入选；11max30排除；12全NULL排除。',PROBLEMS[10122]['answer_sql'].replace('MAX(`t1`.`precipitation`)','AVG(t1.precipitation)'))])

add(10123,'按地区名称聚合影响记录，复合PK避免重复同风暴地区；城市数和风速不参与计数。',[
 c(10123,2,'恰两场风暴影响','>=2不可写>2',{'storm':('Storm_ID',[(1,),(2,),(3,)]),'region':('Region_id,Region_name',[(1,'Single'),(2,'Pair')]),'affected_region':('Region_id,Storm_ID,Number_city_affected',[(1,1,100),(2,1,0),(2,2,0)])},
   ['region_name'],[['Pair']],'Single一场即使100城市也不达标；Pair两场即使0城市仍达标。',PROBLEMS[10123]['answer_sql'].replace('>= 2','> 2')),
 c(10123,3,'同名地区合并记录','按地区ID分组漏掉合并达标名称',{'storm':('Storm_ID',[(1,)]),'region':('Region_id,Region_name',[(10,'Shared'),(11,'Shared'),(12,'Single')]),'affected_region':('Region_id,Storm_ID',[(10,1),(11,1),(12,1)])},
   ['region_name'],[['Shared']],'Shared两个不同地区各一条合计2；Single1排除。',PROBLEMS[10123]['answer_sql'].replace('GROUP BY `t1`.`region_name`','GROUP BY t1.region_id,t1.region_name'))])

add(10124,'老师和学生各按姓+名复合PK；无老师房间不参与连接。必须按老师姓名两列一起分组，唯一冠军。',[
 c(10124,2,'按学生数而非教师名字','教师名字字典序不决定最多学生',{'teachers':('LastName,FirstName,Classroom',[('Z','Zulu',1),('A','Alpha',2)]),'list':('LastName,FirstName,Classroom',[('s','1',1),('s','2',1),('s','3',1),('s','4',2),('s','5',99)])},
   ['firstname','lastname'],[['Zulu','Z']],'Zulu3人，Alpha1人，99教室无教师不统计。',PROBLEMS[10124]['answer_sql'].replace('ORDER BY COUNT(*) DESC','ORDER BY t2.firstname')),
 c(10124,3,'同名不同姓分别统计','只按firstName分组将两个老师学生数合并',{'teachers':('LastName,FirstName,Classroom',[('One','Shared',1),('Two','Shared',2),('Three','Winner',3)]),'list':('LastName,FirstName,Classroom',[('s',str(i),cl) for i,cl in enumerate([1,1,2,2,3,3,3],1)])},
   ['firstname','lastname'],[['Winner','Three']],'两个Shared老师各2人，Winner3；只按名合并Shared4错误。',PROBLEMS[10124]['answer_sql'].replace('GROUP BY `t2`.`firstname`, `t2`.`lastname`','GROUP BY t2.firstname'))])

student_parents={'People':('person_id',[(1,),(2,),(3,),(4,)]),'Students':('student_id',[(1,),(2,),(3,),(4,)])}
add(10125,'注册关系PK(student,course)不能重复；按课程名合并。注册日期非NULL。唯一最多名称。',[
 c(10125,2,'按注册人数而非课程名字','按课程名称排序错误',dict(student_parents,Courses=('course_id,course_name',[(1,'Zulu'),(2,'Alpha'),(3,'Unused')]),Student_Course_Registrations=('student_id,course_id,registration_date',[(1,1,'2020-01-01'),(2,1,'2020-01-01'),(3,1,'2020-01-01'),(1,2,'2020-01-01')])),
   ['course_name'],[['Zulu']],'Zulu3、Alpha1、Unused0；唯一最高Zulu。',PROBLEMS[10125]['answer_sql'].replace('ORDER BY COUNT(*) DESC','ORDER BY t1.course_name')),
 c(10125,3,'同名课程合并','按ID分组将同名课程拆开误选Solo',dict(student_parents,Courses=('course_id,course_name',[(10,'Shared'),(11,'Shared'),(12,'Solo')]),Student_Course_Registrations=('student_id,course_id,registration_date',[(1,10,'2020-01-01'),(2,10,'2020-01-01'),(1,11,'2020-01-01'),(2,11,'2020-01-01'),(1,12,'2020-01-01'),(2,12,'2020-01-01'),(3,12,'2020-01-01')])),
   ['course_name'],[['Shared']],'Shared两个ID各2条总4，Solo3；题意按name而非id。',PROBLEMS[10125]['answer_sql'].replace('GROUP BY `t1`.`course_name`','GROUP BY t1.course_id,t1.course_name'))])

transcript_parents={'Addresses':('address_id',[(1,)]),'Courses':('course_id',[(1,)]),'Departments':('department_id',[(1,)]),'Degree_Programs':('degree_program_id,department_id',[(1,1)]),'Semesters':('semester_id',[(1,)]),'Students':('student_id,current_address_id,permanent_address_id',[(1,1,1)]),'Student_Enrolment':('student_enrolment_id,degree_program_id,semester_id,student_id',[(1,1,1,1)]),'Student_Enrolment_Courses':('student_course_id,course_id,student_enrolment_id',[(1,1,1),(2,1,1),(3,1,1)])}
add(10126,'保留完整学校schema且创建合法学生注册链。内容表无复合主键，计数课程记录；日期NULL允许。',[
 c(10126,2,'同日不同成绩单','按日期合并会错漏不同ID成绩单',dict(transcript_parents,Transcripts=('transcript_id,transcript_date',[(1,'2020-01-01'),(2,'2020-01-01'),(3,'2020-01-01')]),Transcript_Contents=('student_course_id,transcript_id',[(1,1),(2,1),(1,2),(2,2),(3,3)])),
   ['transcript_date','transcript_id'],[['2020-01-01T00:00:00',1],['2020-01-01T00:00:00',2]],'1和2各2条，同日应分别返回两张成绩单；3仅1条。',PROBLEMS[10126]['answer_sql'].replace('GROUP BY `t2`.`transcript_date`, `t1`.`transcript_id`','GROUP BY t2.transcript_date')),
 c(10126,3,'NULL日期仍能达标','COUNT(date)漏掉NULL日期成绩单',dict(transcript_parents,Transcripts=('transcript_id,transcript_date',[(10,None),(11,'2020-02-01')]),Transcript_Contents=('student_course_id,transcript_id',[(1,10),(2,10),(3,11)])),
   ['transcript_date','transcript_id'],[[None,10]],'NULL日期10有2条内容入选，11仅1条。',PROBLEMS[10126]['answer_sql'].replace('COUNT(*)','COUNT(t2.transcript_date)'))])

add(10127,'国家可NULL；不超过3包含3，NULL组按记录计数。stadium与赛事数量无关。',[
 c(10127,2,'三座边界四座排除','<3漏掉三座国家',{'stadium':('ID,Country',[(i,'Three') for i in range(1,4)]+[(i,'Four') for i in range(4,8)]+[(8,'One')])},
   ['country'],[['Three'],['One']],'Three3与One1入选，Four4排除。',PROBLEMS[10127]['answer_sql'].replace('<= 3','< 3')),
 c(10127,3,'四座NULL国籍也超限','COUNT(country)=0错误通过NULL组',{'stadium':('ID,Country',[(i,None) for i in range(1,5)]+[(5,'Known')])},
   ['country'],[['Known']],'NULL组4座超过3，Known1座入选。',PROBLEMS[10127]['answer_sql'].replace('COUNT(*)','COUNT(country)'))])

add(10128,'AVG按参观记录而非展览平均的平均；NULL attendance被忽略；名称分组合并同名艺术家。',[
 c(10128,2,'200严格平均边界','>=200错误包含等于200艺术家',{'artist':('Artist_ID,Name',[(1,'Exact'),(2,'Above')]),'exhibition':('Exhibition_ID,Artist_ID',[(1,1),(2,2)]),'exhibition_record':('Exhibition_ID,Date,Attendance',[(1,'d1',100),(1,'d2',300),(2,'d1',201),(2,'d2',None)])},
   ['name'],[['Above']],'Exact平均200排除；Above唯一非NULL201入选。',PROBLEMS[10128]['answer_sql'].replace('> 200','>= 200')),
 c(10128,3,'平均不是最大参观量','MAX会错误包含均值150艺术家',{'artist':('Artist_ID,Name',[(10,'LowAverage'),(11,'Good')]),'exhibition':('Exhibition_ID,Artist_ID',[(10,10),(11,11)]),'exhibition_record':('Exhibition_ID,Date,Attendance',[(10,'d1',300),(10,'d2',0),(11,'d1',201),(11,'d2',202)])},
   ['name'],[['Good']],'LowAverage(300+0)/2=150排除；Good201.5入选。',PROBLEMS[10128]['answer_sql'].replace('AVG(`t1`.`attendance`)','MAX(t1.attendance)'))])

org_parents={'Organisation_Types':('organisation_type,organisation_type_description',[('lab','Research')]),'Organisations':('organisation_id,organisation_type,organisation_details',[(1,'lab','Lab')]),'Research_Outcomes':('outcome_code,outcome_description',[('a','A'),('b','B'),('c','C')])}
add(10129,'omnis和>=3成果是或关系，UNION去除同一任务两分支重复。Tasks有PK，成果关系无复合PK。',[
 c(10129,2,'两分支重复只返回一次','UNION ALL把同时满足两个条件任务重复返回',dict(org_parents,Projects=('project_id,organisation_id,project_details',[(1,1,'omnis'),(2,1,'other')]),Tasks=('task_id,project_id,task_details',[(1,1,'Both'),(2,2,'None')]),Project_Outcomes=('project_id,outcome_code',[(1,'a'),(1,'b'),(1,'c'),(2,'a'),(2,'b')])),
   ['task_details','task_id','project_id'],[['Both',1,1]],'任务1的项目omnis且三成果，两分支联合仍只一行；任务2仅两成果不入选。',PROBLEMS[10129]['answer_sql'].replace(' UNION ',' UNION ALL ')),
 c(10129,3,'omnis零成果与普通三成果','>=2成果错误把两成果项目纳入',dict(org_parents,Projects=('project_id,organisation_id,project_details',[(10,1,'omnis'),(11,1,'other'),(12,1,'other')]),Tasks=('task_id,project_id,task_details',[(10,10,'NoOutcomes'),(11,11,'Three'),(12,12,'Two')]),Project_Outcomes=('project_id,outcome_code',[(11,'a'),(11,'b'),(11,'c'),(12,'a'),(12,'b')])),
   ['task_details','task_id','project_id'],[['NoOutcomes',10,10],['Three',11,11]],'omnis任务10即无成果也入选；11三成果入选；12两成果排除。',PROBLEMS[10129]['answer_sql'].replace('> 2','>= 2'))])

add(10130,'Orders日期和状态非NULL；同时要求Cancel和food，按顾客名称分组只一行，不按订单去重。',[
 c(10130,2,'产品取消必须同时满足','OR会包含其他商品取消或未取消food',{'Customers':('customer_id,customer_name',[(1,'Right'),(2,'WrongProduct'),(3,'NotCancel')]),'Products':('product_id,product_name',[(1,'food'),(2,'book')]),'Orders':('order_id,customer_id,order_status,date_order_placed',[(1,1,'Placed','2020-01-01'),(2,2,'Placed','2020-01-01'),(3,3,'Placed','2020-01-01')]),'Order_Items':('order_item_id,product_id,order_id,order_item_status',[(1,1,1,'Cancel'),(2,2,2,'Cancel'),(3,1,3,'Done')])},
   ['customer_name'],[['Right']],'仅客户1的food Cancel同一条明细同时满足；2book取消，3food完成均不入选。',PROBLEMS[10130]['answer_sql'].replace("AND `t4`.`product_name` = 'food'","OR `t4`.`product_name` = 'food'")),
 c(10130,3,'一个顾客多次取消','去掉分组会给重复名字',{'Customers':('customer_id,customer_name',[(10,'Shared'),(11,'Shared')]),'Products':('product_id,product_name',[(1,'food')]),'Orders':('order_id,customer_id,order_status,date_order_placed',[(10,10,'Placed','2020-01-01'),(11,11,'Placed','2020-01-01')]),'Order_Items':('order_item_id,product_id,order_id,order_item_status',[(1,1,10,'Cancel'),(2,1,10,'Cancel'),(3,1,11,'Cancel')])},
   ['customer_name'],[['Shared']],'三条明细对应两个同名顾客，按名称分组只一行。',PROBLEMS[10130]['answer_sql'].split(' GROUP BY')[0])])

sale_types={'Ref_Transaction_Types':('transaction_type_code,transaction_type_description',[('SALE','Sale'),('BUY','Buy')])}
add(10131,'必须先过滤SALE再统计；同详情不同投资者不能合并；金额NULL不影响交易记录数。',[
 c(10131,2,'先筛SALE再数两笔','数所有交易错误地把SALE+BUY当两笔出售',dict(sale_types,Investors=('investor_id,Investor_details',[(1,'Mixed'),(2,'SaleOnly')]),Transactions=('transaction_id,investor_id,transaction_type_code',[(1,1,'SALE'),(2,1,'BUY'),(3,2,'SALE'),(4,2,'SALE')])),
   ['investor_id','Investor_details'],[[2,'SaleOnly']],'1只有一SALE，不合格；2恰两SALE合格。',PROBLEMS[10131]['answer_sql'].replace("WHERE `t2`.`transaction_type_code` = 'SALE' ",'')),
 c(10131,3,'NULL金额的SALE也计数','COUNT金额漏掉两笔NULL金额的合法出售交易',dict(sale_types,Investors=('investor_id,Investor_details',[(10,None),(11,'Single')]),Transactions=('transaction_id,investor_id,transaction_type_code,amount_of_transaction',[(1,10,'SALE',None),(2,10,'SALE',None),(3,11,'SALE',100)])),
   ['investor_id','Investor_details'],[[10,None]],'10两笔SALE即金额NULL仍达标，详情NULL原样输出；11一笔不达标。',PROBLEMS[10131]['answer_sql'].replace('COUNT(*)','COUNT(t2.amount_of_transaction)'))])

if __name__=='__main__': emit(entries)
