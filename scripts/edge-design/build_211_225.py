from design_helpers import PROBLEMS,case,problem,emit
out=[]
def ans(pid): return PROBLEMS[pid]['answer_sql']
def add(pid,r,ds,**extra): out.append(problem(pid,r,[case(pid,i+2,*d) for i,d in enumerate(ds)],**extra))

add(257,'每员工Project唯一且引用Employees；按团队平均比较，严格大于且按员工项目升序。',[
 ('团队与全局均值区分','团队高均值中的员工不一定高于本队平均。',{'Employees':[(1,'a','A'),(2,'b','A'),(3,'c','B'),(4,'d','B')],'Project':[(1,1,90),(2,2,100),(1,3,1),(2,4,3)]},['employee_id','project_id','employee_name','project_workload'],[[2,2,'b',100],[4,2,'d',3]],'A平均95只有2=100；B平均2只有4=3。',ans(257).replace('AVG(workload) OVER(PARTITION BY team)','AVG(workload) OVER()'),'全局48.5错收1漏4。'),
 ('相等平均与单人团队','等于平均不入选，单人团队无高于自身平均者。',{'Employees':[(1,'a','A'),(2,'b','A'),(3,'c','B')],'Project':[(1,1,5),(2,2,5),(3,3,9)]},['employee_id','project_id','employee_name','project_workload'],[],'A两人均5，B单人9，均没有严格超过。',ans(257).replace('project_workload > avg_team_workload','project_workload >= avg_team_workload'),'错误全部入选。')])

add(259,'email小写，id唯一；取@后域名并严格以.com结尾，逐记录计数按域名升序。',[
 ('后缀与子域名','末尾.com才有效，.com.cn不符合。',{'Emails':[(1,'a@z.com'),(2,'b@z.com'),(3,'c@a.com'),(4,'d@z.com.cn')]},['email_domain','count'],[['a.com',1],['z.com',2]],'a.com1，z.com2，z.com.cn末尾cn排除。',ans(259).replace("LIKE '%.com'","LIKE '%.com%'"),'错误包含z.com.cn。'),
 ('重复域名独立记录','两邮箱可同域名，域名前后位置正确。',{'Emails':[(7,'a@x.com'),(8,'b@x.com'),(9,'c@sub.x.com'),(10,'d@x.org')]},['email_domain','count'],[['sub.x.com',1],['x.com',2]],'sub.x.com是独立完整域名1，x.com2。',ans(259).replace("SUBSTRING_INDEX(email, '@', -1)","SUBSTRING_INDEX(email, '@', 1)"),'把邮箱用户名当域名。')])

sessions=ans(260).replace('TIMESTAMPDIFF(HOUR, prev_session_end, session_start) <= 12','TIMESTAMPDIFF(SECOND, prev_session_end, session_start) BETWEEN 0 AND 43200')
add(260,'session_id唯一，起止按时序合法不重叠；同用户同类型相邻会话，精确12小时包含，多1秒排除。',[
 ('十二小时一秒误截断','不能使用HOUR截断导致12h1s也通过。',{'Sessions':[(1,'2023-01-01 00:00:00','2023-01-01 01:00:00',1,'Viewer'),(1,'2023-01-01 13:00:00','2023-01-01 14:00:00',2,'Viewer'),(2,'2023-01-01 00:00:00','2023-01-01 01:00:00',3,'Viewer'),(2,'2023-01-01 13:00:01','2023-01-01 14:00:00',4,'Viewer')]},['user_id'],[[1]],'1差43200秒符合，2差43201秒排除。',ans(260),'原HOUR返回12，错误收用户2。'),
 ('不同类型相近不算','Viewer/Streamer虽紧邻，但须相同类型。',{'Sessions':[(3,'2023-01-01 00:00:00','2023-01-01 01:00:00',1,'Viewer'),(3,'2023-01-01 02:00:00','2023-01-01 03:00:00',2,'Streamer'),(4,'2023-01-01 00:00:00','2023-01-01 01:00:00',3,'Viewer'),(4,'2023-01-01 02:00:00','2023-01-01 03:00:00',4,'Viewer')]},['user_id'],[[4]],'3各类型仅一次；4同类型间隔1小时。',sessions.replace('PARTITION BY user_id, session_type','PARTITION BY user_id'),'忽略类型错误收3。')],referenceIssue='TIMESTAMPDIFF(HOUR)舍去余秒，12h1s被误当12h。',proposedAnswerSql=sessions)

add(261,'id唯一有序，每柱宽1，高度非负；雨水逐柱min(左右最高)-本高度累计。',[
 ('凹谷与高右墙','两个中柱分别2及3水量。',{'Heights':[(1,3),(2,1),(3,0),(4,4)]},['total_trapped_water'],[[5]],'左右墙3/4，柱2水3-1=2，柱3水3-0=3，总5。',ans(261).replace('LEAST(prev_max_height, next_max_height)','GREATEST(prev_max_height, next_max_height)'),'max误以更高墙蓄水变9。'),
 ('单调高度没有水','有高柱不意味着存在封闭谷。',{'Heights':[(1,1),(2,2),(3,3)]},['total_trapped_water'],[[0]],'每柱一侧最高等自身，水量均0。',ans(261).replace('LEAST(prev_max_height, next_max_height)','GREATEST(prev_max_height, next_max_height)'),'另一侧高墙误产生3水。')])

tags=ans(262).replace('MONTH(tweet_date) = 2',"tweet_date BETWEEN '2024-02-01' AND '2024-02-29'")
add(262,'每tweet唯一且一个tag，只2024年2月；次数与名称降序取3，闰日包含。',[
 ('年份与二月闰日','外年二月不能参与。',{'Tweets':[(1,1,'2024-02-29','x #A'),(1,2,'2024-02-01','#A'),(1,3,'2023-02-01','#Z'),(1,4,'2023-02-02','#Z'),(1,5,'2023-02-03','#Z')]},['hashtag','hashtag_count'],[['#A',2]],'只有2024两条A，2023的Z三条都排除。',ans(262),'原只MONTH包括2023二月Z。'),
 ('前3名称并列排序','四个标签各一次，按名称降序截取。',{'Tweets':[(1,1,'2024-02-01','one #A'),(1,2,'2024-02-02','two #Z tail'),(1,3,'2024-02-03','#C'),(1,4,'2024-02-04','#B')]},['hashtag','hashtag_count'],[['#Z',1],['#C',1],['#B',1]],'各1，名称降序Z/C/B取三，A排除。',tags.replace('hashtag_count DESC, hashtag DESC','hashtag_count DESC, hashtag ASC'),'反向排序得A/B/C。')],referenceIssue='原只过滤MONTH=2，纳入其他年份二月。',proposedAnswerSql=tags)

burst=ans(263).replace('WHERE Post2.post_date BETWEEN',"WHERE Post1.post_date BETWEEN '2024-02-01' AND '2024-02-28' AND Post2.post_date BETWEEN '2024-02-01' AND '2024-02-28' AND Post2.post_date BETWEEN")
add(263,'仅2024Feb1..28，固定4周平均；任意连续7天含起末，最高>=2倍均周频率；按用户升序。',[
 ('二月29与外月不能制造突发','四周分散四条最多1，外期聚集不计。',{'Posts':[(1,1,'2024-02-01'),(2,1,'2024-02-08'),(3,1,'2024-02-15'),(4,1,'2024-02-22'),(5,1,'2024-02-29'),(6,1,'2024-02-29'),(7,1,'2024-03-01'),(8,2,'2024-02-28')]},['user_id','max_7day_posts','avg_weekly_posts'],[[2,1,.25]],'1目标4条均周1，最高7日1<2不突发；2单条max1>=.5。',ans(263),'原未限制滑窗日期，1在Feb29/Mar1聚集3条误入。'),
 ('恰好两倍及第八天排除','Feb1与7在7天内，Feb8需另窗。',{'Posts':[(1,1,'2024-02-01'),(2,1,'2024-02-07'),(3,1,'2024-02-15'),(4,1,'2024-02-23'),(5,2,'2024-02-01'),(6,2,'2024-02-08'),(7,2,'2024-02-15'),(8,2,'2024-02-22')]},['user_id','max_7day_posts','avg_weekly_posts'],[[1,2,1]],'1总4平均1，max2等2倍符合；2相距7天每7日窗最多1不符合。',burst.replace('max_7day_posts >= avg_weekly_posts * 2','max_7day_posts > avg_weekly_posts * 2'),'漏恰好倍数用户1。')],referenceIssue='原SevenDayPostCounts未限制Feb1..28，外期帖子影响最高7天计数。',proposedAnswerSql=burst)

fri=[[w,m,0] for w in range(1,5) for m in ['Premium','VIP']]
add(265,'购买限定2023Nov，用户枚举；四周五×Premium/VIP共8行，无购买0；标准会员不计。',[
 ('多笔与非周五及标准','同Premium同日两笔相加，周四和标准不计。',{'Users':[(1,'Premium'),(2,'VIP'),(3,'Standard')],'Purchases':[(1,'2023-11-03',1),(1,'2023-11-03',2),(1,'2023-11-02',100),(3,'2023-11-03',100)]},['week_of_month','membership','total_amount'],[[w,m,3 if (w,m)==(1,'Premium') else 0] for w,m,_ in fri],'仅Nov3 Premium1+2=3，其他7行0。',ans(265).replace('SUM(Purchases.amount_spend)','COUNT(Purchases.amount_spend)'),'计次数2代替金额3。'),
 ('全无购买','会员存在也必须8组合0。',{'Users':[(1,'VIP')]},['week_of_month','membership','total_amount'],fri,'四周五两会员每组0。',ans(265).replace('LEFT JOIN Purchases','INNER JOIN Purchases'),'空购买漏全部8行。')])

add(266,'联系人ID唯一，call三列唯一；各类型取最长3次通话，不按联系人合并；不含第三名并列，按type/duration/name DESC，HH:MM:SS。',[
 ('小时分钟秒格式及类型独立','每种类型单独排行。',{'Contacts':[(1,'A','x'),(2,'B','x'),(3,'C','x'),(4,'D','x')],'Calls':[(1,'incoming',3661),(2,'incoming',3600),(3,'incoming',59),(4,'incoming',1),(4,'outgoing',2)]},['first_name','type','duration_formatted'],[['D','outgoing','00:00:02'],['A','incoming','01:01:01'],['B','incoming','01:00:00'],['C','incoming','00:00:59']],'outgoing仅D2；incoming3661/3600/59前三，1秒排除。',ans(266).replace('PARTITION BY type',''),'全局排行漏独立类型outgoing。'),
 ('同联系人多次通话分别排名','同联系人不同合法时长是独立通话，不能先取每人的最长通话。',{'Contacts':[(1,'A','x'),(2,'B','x'),(3,'C','x')],'Calls':[(1,'incoming',120),(1,'incoming',90),(2,'incoming',60),(3,'incoming',30)]},['first_name','type','duration_formatted'],[['A','incoming','00:02:00'],['A','incoming','00:01:30'],['B','incoming','00:01:00']],'四次通话时长120/90/60/30，前三次包含A两次及B一次，C30秒排除，无截止名次并列。',ans(266).replace('FROM Calls','FROM (SELECT contact_id, type, MAX(duration) AS duration FROM Calls GROUP BY contact_id, type) AS Calls'),'按联系人先取MAX会漏A90秒并误收C30秒。')])

add(267,'每服务器起停对齐，跨服务器累计秒数后除86400向下取整，不能每会话先舍整天。',[
 ('两不足一天合成一天','两个服务器各12小时，共24小时1天。',{'Servers':[(1,'2023-01-01 00:00:00','start'),(1,'2023-01-01 12:00:00','stop'),(2,'2023-01-01 00:00:00','start'),(2,'2023-01-01 12:00:00','stop')]},['total_uptime_days'],[[1]],'43200+43200=86400秒，1天。',ans(267).replace('TIMESTAMPDIFF(SECOND, status_time, next_status_time)','FLOOR(TIMESTAMPDIFF(SECOND, status_time, next_status_time)/86400)*86400'),'每段先舍天均0。'),
 ('一天差一秒','86399秒必须0天。',{'Servers':[(1,'2023-01-01 00:00:00','start'),(1,'2023-01-01 23:59:59','stop')]},['total_uptime_days'],[[0]],'总86399/86400不足1，FLOOR为0。',ans(267).replace('FLOOR(','CEIL('),'向上取整错误1天。')])

invalid=ans(269).replace('LENGTH(content)','CHAR_LENGTH(content)').replace("LENGTH(REPLACE(content,", "CHAR_LENGTH(REPLACE(content,")
add(269,'tweet_id唯一；按字符数>140，或@/#超过3；阈值等号不无效，按ID升序。',[
 ('字符与标签等号','140字符及3提及/标签合法，141/4非法。',{'Tweets':[(9,'a'*140),(2,'a'*141),(3,'@a @b @c'),(4,'@a @b @c @d'),(5,'#a #b #c'),(6,'#a #b #c #d')]},['tweet_id'],[[2],[4],[6]],'2字符141；4四@；6四#非法，其他等界合法。',invalid.replace('> 140','>= 140'),'错误收140字符tweet9。'),
 ('多字节字符','50汉字为50字符不是150字节。',{'Tweets':[(1,'中'*50),(2,'a'*141),(3,'#x #y #z #w')]},['tweet_id'],[[2],[3]],'1仅50字符合法，2为141字符、3四tag不合法。',ans(269),'原LENGTH按字节，50汉字150字节误判1。')],referenceIssue='原LENGTH按字节计算长度，50个中文字符150字节被判超过140字符。',proposedAnswerSql=invalid)

add(271,'停车同车不重叠；总费用除总时长而非费率平均；每停车场累计时间选最大且车ID排序。',[
 ('单次最长不是累计最长','lot1两个1h合2，lot2一次1.5h，最久lot1。',{'ParkingTransactions':[(1,1,'2023-01-01 00:00:00','2023-01-01 01:00:00',2),(1,1,'2023-01-02 00:00:00','2023-01-02 01:00:00',2),(2,1,'2023-01-03 00:00:00','2023-01-03 01:30:00',3)]},['car_id','total_fee_paid','avg_hourly_fee','most_time_lot'],[[1,7,2,1]],'总7/3.5h=2，lot1=2h大于lot2=1.5h。',ans(271).replace('SUM(TIMESTAMPDIFF(MINUTE, entry_time, exit_time)) AS duration_per_lot','MAX(TIMESTAMPDIFF(MINUTE, entry_time, exit_time)) AS duration_per_lot'),'只比单次误选lot2。'),
 ('总时长费率','1h费10和3h费6总16/4=4。',{'ParkingTransactions':[(1,9,'2023-01-01 00:00:00','2023-01-01 01:00:00',10),(2,9,'2023-01-02 00:00:00','2023-01-02 03:00:00',6)]},['car_id','total_fee_paid','avg_hourly_fee','most_time_lot'],[[9,16,4,2]],'总费用16时长4h，lot2时间3h最长。',ans(271).replace('Cars.total_fee_paid * 60 / Cars.total_duration','Cars.total_fee_paid / Cars.total_duration'),'漏分钟转小时，费率变.07。')])

add(272,'emails与texts复合唯一；按日期差=1且Verified，日历第二天不要求满24h；用户升序。',[
 ('跨年一秒也第二天','Dec31最后秒至Jan1首秒是第二天。',{'emails':[(1,9,'2023-12-31 23:59:59'),(2,2,'2024-01-01 00:00:00')],'texts':[(1,1,'Verified','2024-01-01 00:00:00'),(2,2,'Verified','2024-01-01 23:59:59')]},['user_id'],[[9]],'9日期差1，2同日差0。',ans(272).replace('DATEDIFF(texts.action_date, emails.signup_date) = 1','TIMESTAMPDIFF(DAY, emails.signup_date, texts.action_date) = 1'),'完整24h计0漏9。'),
 ('动作与隔日排除','Not Verified和隔两天Verified都排除。',{'emails':[(1,3,'2024-01-01'),(2,2,'2024-01-01'),(3,1,'2024-01-01')],'texts':[(1,1,'Not Verified','2024-01-02'),(2,2,'Verified','2024-01-03'),(3,3,'Verified','2024-01-02')]},['user_id'],[[1]],'1已验证第二天；2隔2日，3未验证。',ans(272).replace("texts.signup_action = 'Verified'",'1=1'),'误收未验证3。')])

all_a="SELECT s.student_id FROM students s WHERE EXISTS(SELECT 1 FROM courses c WHERE c.major=s.major) AND NOT EXISTS(SELECT 1 FROM courses c WHERE c.major=s.major AND (NOT EXISTS(SELECT 1 FROM enrollments e WHERE e.student_id=s.student_id AND e.course_id=c.course_id) OR EXISTS(SELECT 1 FROM enrollments e WHERE e.student_id=s.student_id AND e.course_id=c.course_id AND e.grade<>'A'))) ORDER BY s.student_id"
add(273,'学生/课程ID唯一，报名(学生,课,学期)唯一；本专业所有课均修且所有成绩A，重修不能凑不同课程。',[
 ('缺课与外专业成绩','本专业2门均A才返回，外专业B不影响。',{'students':[(1,'a','M'),(2,'b','M')],'courses':[(1,'c1',3,'M'),(2,'c2',3,'M'),(3,'other',3,'N')],'enrollments':[(1,1,'s','A'),(1,2,'s','A'),(1,3,'s','B'),(2,1,'s','A')]},['student_id'],[[1]],'1本专业1/2均A，外专业3不计；2缺课程2。',all_a.replace("e.grade<>'A'","e.grade='A'"),'反向成绩检查排除1。'),
 ('重修同课不能代替漏课','两次同课A仍缺另一课。',{'students':[(3,'c','M')],'courses':[(1,'c1',3,'M'),(2,'c2',3,'M')],'enrollments':[(3,1,'s1','A'),(3,1,'s2','A')]},['student_id'],[],'3只修课程1两次，未修课程2，不满足所有课。',ans(273),'原累加A行数2等课程数2误收3。')],referenceIssue='原SUM按报名行数，重修同课两次A可以代替漏修另一课。',proposedAnswerSql=all_a)

best2="SELECT s.student_id FROM students s WHERE NOT EXISTS(SELECT 1 FROM courses c WHERE c.major=s.major AND c.mandatory='yes' AND (NOT EXISTS(SELECT 1 FROM enrollments e WHERE e.student_id=s.student_id AND e.course_id=c.course_id) OR EXISTS(SELECT 1 FROM enrollments e WHERE e.student_id=s.student_id AND e.course_id=c.course_id AND e.grade<>'A'))) AND (SELECT COUNT(DISTINCT c.course_id) FROM courses c JOIN enrollments e ON e.course_id=c.course_id WHERE e.student_id=s.student_id AND c.major=s.major AND c.mandatory='no' AND e.grade IN('A','B'))>=2 AND (SELECT AVG(e.GPA) FROM enrollments e WHERE e.student_id=s.student_id)>=2.5 ORDER BY s.student_id"
courses2=[(1,'must',3,'M','yes'),(2,'e1',3,'M','no'),(3,'e2',3,'M','no')]
add(274,'所有必修A，至少2门本专业选修A/B，全报名平均GPA>=2.5且不提前舍入。',[
 ('选修低于B排除','其他条件都满足，但C选修不得计数。',{'students':[(1,'a','M'),(2,'b','M')],'courses':courses2,'enrollments':[(1,1,'s','A',4),(1,2,'s','B',3),(1,3,'s','B',3),(2,1,'s','A',4),(2,2,'s','C',3),(2,3,'s','B',3)]},['student_id'],[[1]],'1选修B/B，平均10/3达标；2一门C只有一门B选修不足。',ans(274),'原elective_count没筛成绩误收2。'),
 ('GPA不能提前舍入','2.49不能round为2.5后通过。',{'students':[(3,'c','M'),(4,'d','M')],'courses':courses2,'enrollments':[(3,1,'s','A',2.49),(3,2,'s','B',2.49),(3,3,'s','B',2.49),(4,1,'s','A',2.5),(4,2,'s','B',2.5),(4,3,'s','B',2.5)]},['student_id'],[[4]],'3均2.49不足2.5；4均2.5等界通过。',ans(274),'原ROUND(...,1)使2.49变2.5误收3。')],referenceIssue='原选修计数不检查等级B以上；原提前ROUND GPA一位使2.49达到2.5。按题意平均采用AVG所有报名GPA。',proposedAnswerSql=best2)

add(275,'(州,城市)唯一，城市按名称升序以逗号空格拼接，州升序。',[
 ('乱序城市与跨州同名','城市排序在各州组内独立。',{'cities':[('Z','Beta'),('A','Zed'),('A','Alpha'),('Z','Alpha')]},['state','cities'],[['A','Alpha, Zed'],['Z','Alpha, Beta']],'A两城Alpha/Zed，Z两城Alpha/Beta，各升序。',ans(275).replace('city ORDER BY city','city ORDER BY city DESC'),'城市组内顺序反向。'),
 ('单城与多词城名','单城无分隔符，多词名称保持完整。',{'cities':[('B','New York'),('A','San Diego'),('A','Los Angeles')]},['state','cities'],[['A','Los Angeles, San Diego'],['B','New York']],'A两名排序Los Angeles/San Diego，B单名不分割。',ans(275).replace("SEPARATOR ', '","SEPARATOR ','"),'漏逗号后的空格。')])
emit(out)
