from design_helpers import PROBLEMS,case,problem,emit
out=[]
def add(pid,review,ds,**extra): out.append(problem(pid,review,[case(pid,i+2,*d) for i,d in enumerate(ds)],**extra))
def ans(pid): return PROBLEMS[pid]['answer_sql']

add(144,'箱/小盒ID唯一，chest_id可NULL，可在多个箱引用同一盒如原例；未装入箱的盒不计，水果非负，输出总体一行。',[
 ('同盒多次引用与未引用盒','每箱独立加盒内容，不能全表盒总量只加一次。',{'Boxes':[(1,1,1,2),(2,1,3,4),(3,None,5,6)],'Chests':[(1,7,8),(2,100,100)]},['apple_count','orange_count'],[[23,28]],'苹果1+7+3+7+5=23，橘2+8+4+8+6=28，盒2不装箱排除。',ans(144).replace('LEFT JOIN','INNER JOIN'),'无盒箱3被漏，变18/22。'),
 ('全无小盒且零水果','NULL盒引用仍保留箱内水果；空盒表合法。',{'Boxes':[(1,None,0,3),(2,None,5,0)]},['apple_count','orange_count'],[[5,3]],'两箱各自水果合5/3，NULL附加量为0。',ans(144).replace('IFNULL(Chests.apple_count, 0)','Chests.apple_count').replace('IFNULL(Chests.orange_count, 0)','Chests.orange_count'),'NULL传播让两总数NULL。')])

add(145,'(用户,粉丝)唯一；同粉丝可关注多人，双向关系合法；按用户ID，不包括仅当粉丝出现的ID。',[
 ('双向及公共粉丝','统计被关注user，不是follower出度。',{'Followers':[(9,1),(9,2),(2,1),(1,2)]},['user_id','followers_count'],[[1,1],[2,1],[9,2]],'user1一粉丝2，user2一粉丝1，user9两个粉丝。',ans(145).replace('GROUP BY 1','GROUP BY follower_id'),'按粉丝ID聚合漏用户9且合并不同用户。'),
 ('全同一粉丝关注不同人','一个共同粉丝不意味着只保留一个用户。',{'Followers':[(5,1),(3,1),(7,1)]},['user_id','followers_count'],[[3,1],[5,1],[7,1]],'3/5/7各1，粉丝1无被关注记录不输出。',ans(145).replace('COUNT(follower_id)','SUM(follower_id + 1)'),'把粉丝ID数值作为数量错误各2。')])

add(146,'员工ID唯一，上级可NULL；只统计直接汇报，下级也可为经理；均龄四舍五入整数，姓名可重复。',[
 ('直属与间接下属和半岁舍入','父经理只算直属2人，子经理直属1人。',{'Employees':[(1,'top',None,60),(2,'mid',1,20),(3,'peer',1,21),(4,'leaf',2,30),(5,'idle',None,40)]},['employee_id','name','reports_count','average_age'],[[1,'top',2,21],[2,'mid',1,30]],'top直属20/21均20.5→21，mid直属30，leaf/idle非经理。',ans(146).replace('ROUND(AVG(Employee.age))','FLOOR(AVG(Employee.age))'),'20.5应21而截断20。'),
 ('同名独立经理','经理按员工ID而非名字，不能合并。',{'Employees':[(1,'same',None,50),(2,'same',None,60),(3,'x',1,20),(4,'y',2,40)]},['employee_id','name','reports_count','average_age'],[[1,'same',1,20],[2,'same',1,40]],'两same经理各1下属，均龄分别20和40。',ans(146).replace('GROUP BY 1','GROUP BY Manager.name'),'同名合并2下属均30只一行。')])

add(147,'(员工,日期,入时)唯一，1≤in<out≤1440；同员工同日进出不交叠，多段相加而非跨度；按员工日期。',[
 ('多段和极限分钟','一天进出之间空档不计，1/1440边界合法。',{'Employees':[(1,'2020-01-01',1,2),(1,'2020-01-01',1439,1440)]},['day','emp_id','total_time'],[['2020-01-01',1,2]],'两个一分区间总2，不是跨度1439。',ans(147).replace('SUM(out_time - in_time)','MAX(out_time)-MIN(in_time)'),'跨度包括空档错误1439。'),
 ('不同日期不同员工分开','同员工跨日及同日不同员工独立。',{'Employees':[(1,'2020-01-01',1,11),(1,'2020-01-02',1,21),(2,'2020-01-01',1,31)]},['day','emp_id','total_time'],[['2020-01-01',1,10],['2020-01-02',1,20],['2020-01-01',2,30]],'三组合10/20/30，各自计。',ans(147).replace('GROUP BY 1, 2','GROUP BY 2'),'忽略日期合并员工1两日30。')])

add(151,'(产品,商店)唯一，商店枚举三种，缺失输出NULL；价格0合法应区别未出售。',[
 ('仅一个商店与零价','0应保留，不用0填充缺失。',{'Products':[(1,'store2',0),(2,'store3',7)]},['product_id','store1','store2','store3'],[[1,None,0,None],[2,None,None,7]],'产品1仅store2零价，产品2仅store3七，其余NULL。',ans(151).replace('THEN price END','THEN price ELSE 0 END'),'缺失填0混淆NULL。'),
 ('全商店不同价格同产品','三店各自pivot，不是产品最高价格复制。',{'Products':[(1,'store1',3),(1,'store2',9),(1,'store3',5),(2,'store1',2)]},['product_id','store1','store2','store3'],[[1,3,9,5],[2,2,None,None]],'产品1三店3/9/5，产品2店1二。',ans(151).replace("store = 'store2'","store = 'store1'"),'store2列复制store1变3/2。')])

add(152,'球员及年度ID唯一；每年四赛事冠军引用存在，一人同年可多冠；无冠者排除，同名允许。',[
 ('一人横扫四冠和零冠者','一行年记录中同ID四次均算4，不是获冠年份数。',{'Players':[(1,'a'),(2,'b')],'Championships':[(2020,1,1,1,1)]},['player_id','player_name','grand_slams_count'],[[1,'a',4]],'a同年四冠总4，b零冠无行。',"SELECT p.player_id,p.player_name,COUNT(*) grand_slams_count FROM Players p JOIN Championships c ON p.player_id IN(c.Wimbledon,c.Fr_open,c.US_open,c.Au_open) GROUP BY p.player_id",'COUNT年记录只有1而不是四冠。'),
 ('同名球员跨年及多赛冠军','按ID独立，四列累计总8。',{'Players':[(1,'same'),(2,'same')],'Championships':[(2020,1,1,2,2),(2021,2,1,2,2)]},['player_id','player_name','grand_slams_count'],[[1,'same',3],[2,'same',5]],'球员1两加一3，球员2两加三5。',ans(152).replace('GROUP BY 1','GROUP BY Players.player_name'),'同名合并总8一行。')])

add(153,'(员工,部门)唯一，单部门标记N；多部门恰好一个Y，部门ID大小和主部门无关。',[
 ('单部门N与多部门Y','不能只筛Y而漏单部门员工。',{'Employee':[(1,9,'N'),(2,1,'N'),(2,2,'Y')]},['employee_id','department_id'],[[1,9],[2,2]],'1唯一部门9默认主，2主2。',"SELECT employee_id,department_id FROM Employee WHERE primary_flag='Y'",'只有Y漏单部门1。'),
 ('相同部门成员主部门互换','选择flag不是最大或最小部门ID。',{'Employee':[(1,1,'N'),(1,9,'Y'),(2,1,'Y'),(2,9,'N')]},['employee_id','department_id'],[[1,9],[2,1]],'1主9，2主1，不能按部门ID极值。',"SELECT employee_id,MIN(department_id) department_id FROM Employee GROUP BY employee_id",'选最小部门漏1的主9。')])

add(154,'product_id唯一，店价可NULL表示未卖，0表示在卖；展开每产品每个非NULL商店价格。',[
 ('全NULL产品与零价产品','全NULL不输出，零价应输出。',{'Products':[(1,None,None,None),(2,0,None,5)]},['product_id','store','price'],[[2,'store1',0],[2,'store3',5]],'1没任何店；2店1零价、店3五。',ans(154).replace('WHERE store1 IS NOT NULL','WHERE store1>0'),'价格0被漏掉。'),
 ('相同价格三店全部保留','店名是身份，相同价格并非重复商品店记录。',{'Products':[(1,7,7,7),(2,None,7,None)]},['product_id','store','price'],[[1,'store1',7],[1,'store2',7],[1,'store3',7],[2,'store2',7]],'1三个商店均7，2只有store2。',ans(154).replace("'store2'","'store1'"),'错误店标签让store2变store1。')])

add(155,'session/ad ID唯一，start≤end，单客户剧集不交叠；广告双方客户匹配且时间闭区间。',[
 ('首尾边界广告及点区间','边界计入，start=end也可有广告。',{'Playback':[(1,1,1,5),(2,1,6,9),(3,2,3,3),(4,2,10,12)],'Ads':[(1,1,1),(2,1,9),(3,2,3)]},['session_id'],[[4]],'1起点、2终点、3点时刻都有广告，4无。',ans(155).replace('Ads.timestamp BETWEEN Playback.start_time AND Playback.end_time','Ads.timestamp>Playback.start_time AND Ads.timestamp<Playback.end_time'),'开区间把首尾广告都漏判。'),
 ('不同客户同时间及区间外广告','广告必须匹配客户，前后广告不污染本集。',{'Playback':[(1,1,10,20),(2,2,10,20)],'Ads':[(1,1,9),(2,1,21),(3,2,15)]},['session_id'],[[1]],'客户1广告都在外，session1无广告；session2有15。',ans(155).replace('Playback.customer_id = Ads.customer_id','1=1'),'跨客户把session1误判有广告。')])

users={i:(i,'p'+str(i)+'@x','p'+str(i)) for i in range(1,14)}
add(156,'赛事ID连续唯一，每场三奖不同人、引用用户存在；三连续任意奖或三不同场金牌任一条件，结果人去重。',[
 ('银牌连续三场与两金牌非连续','三银达条件，两金不够；不能仅统计金牌。',{'Users':[users[i] for i in range(1,7)],'Contests':[(10,1,3,4),(11,2,3,5),(12,1,3,6)]},['name','mail'],[['p3','p3@x']],'3在10/11/12三银；1仅10/12两金，无三连，其他一牌。',ans(156).replace('HAVING COUNT(*) >= 3','HAVING COUNT(*) >= 2'),'阈值两牌错误加入1。'),
 ('三场非连续金牌','金牌场不连续也符合，连续任意奖是另一独立条件。',{'Users':list(users.values()),'Contests':[(1,1,2,3),(2,4,5,6),(3,1,7,8),(4,9,10,11),(5,1,12,13)]},['name','mail'],[['p1','p1@x']],'1金牌1/3/5共3，没人三连，其他人仅一次。',ans(156).replace('HAVING COUNT(*) >= 3','HAVING COUNT(*) >= 4'),'阈值变4错误漏恰好三金。')])

add(157,'(客户,年)唯一，收入可正负零；目标固定2021，严格正收入。',[
 ('收入零负正临界','零不能视作正。',{'Customers':[(1,2021,0),(2,2021,-1),(3,2021,1)]},['customer_id'],[[3]],'只有1>0的客户3，零和负都不符合。',ans(157).replace('revenue > 0','revenue >= 0'),'包含零收入客户1。'),
 ('外年收入不能合并','同客户外年正收入不改变2021负收入；无2021记录不输出。',{'Customers':[(1,2020,100),(1,2021,-1),(2,2022,100),(3,2021,5),(3,2020,-100)]},['customer_id'],[[3]],'1目标年负，2无目标年，3目标年正5虽上年负仍输出。',ans(157).replace('year = 2021 AND ','') ,'忽略年份引入1/2。')])

league="""WITH Played AS (
 SELECT home_team_id team_id, home_team_goals gf, away_team_goals ga,
 CASE WHEN home_team_goals>away_team_goals THEN 3 WHEN home_team_goals=away_team_goals THEN 1 ELSE 0 END pts FROM Matches
 UNION ALL SELECT away_team_id,away_team_goals,home_team_goals,
 CASE WHEN away_team_goals>home_team_goals THEN 3 WHEN home_team_goals=away_team_goals THEN 1 ELSE 0 END FROM Matches
) SELECT t.team_name,COUNT(p.team_id) matches_played,COALESCE(SUM(p.pts),0) points,
 COALESCE(SUM(p.gf),0) goal_for,COALESCE(SUM(p.ga),0) goal_against,COALESCE(SUM(p.gf-p.ga),0) goal_diff
 FROM Teams t LEFT JOIN Played p ON t.team_id=p.team_id GROUP BY t.team_id,t.team_name
 ORDER BY points DESC,goal_diff DESC,team_name"""
lc=['team_name','matches_played','points','goal_for','goal_against','goal_diff']
add(159,'队ID及主客队组合唯一，主客不同，进球非负；同名队允许仍独立统计，全部队伍报告包括未赛队零统计。',[
 ('同名球队不能合并','同名球队不同ID，两次对赛一胜一平。',{'Teams':[(1,'same'),(2,'same')],'Matches':[(1,2,2,1),(2,1,0,0)]},lc,[['same',2,4,2,1,1],['same',2,1,1,2,-1]],'队1主胜3+客平1=4、进2失1；队2败0+主平1=1、进1失2。',ans(159),'原按名字合并两same队，比赛数4、积分5，错误。'),
 ('未赛队与同积分净胜排序','赢者3积分，两个0积分球队按净胜球使未赛队领先输者。',{'Teams':[(1,'winner'),(2,'loser'),(3,'idle')],'Matches':[(1,2,1,0)]},lc,[['winner',1,3,1,0,1],['idle',0,0,0,0,0],['loser',1,0,0,1,-1]],'winner胜1净胜1，idle全0，loser败净胜-1；0积分idle先loser。',ans(159),'INNER JOIN遗漏未赛idle。')],referenceIssue='队名未声明唯一，原GROUP BY名字合并独立队；INNER JOIN未报告未赛队。建议按队ID分组且LEFT JOIN保留零统计。',proposedAnswerSql=league)

add(160,'账户/交易ID唯一，额度非负，金额正，Creditor才计收入；必须相邻日历月且严格超过，含跨年。',[
 ('跨年相邻与同年缺月','Dec-Jan是相邻；Jan-Mar不是，缺月不能当行相邻。',{'Accounts':[(1,10),(2,10)],'Transactions':[(1,1,'creditor',11,'2020-12-31 23:59:59'),(2,1,'creditor',11,'2021-01-01 00:00:00'),(3,2,'creditor',11,'2021-01-01 00:00:00'),(4,2,'creditor',11,'2021-03-01 00:00:00')]},['account_id'],[[1]],'1Dec/Jan超过且连续；2Jan/Mar跨Feb缺月。',ans(160).replace('PERIOD_DIFF(NextMonth.month, CurrMonth.month) = 1','NextMonth.month - CurrMonth.month = 1'),'YYYYMM相减Dec-Jan为89漏跨年。'),
 ('月累计及等额与取款排除','多笔累计超过限额，取款不扣收入；等于不算超过。',{'Accounts':[(1,10),(2,10)],'Transactions':[(1,1,'creditor',6,'2021-01-01'),(2,1,'creditor',5,'2021-01-02'),(3,1,'debtor',100,'2021-01-03'),(4,1,'creditor',11,'2021-02-01'),(5,2,'creditor',10,'2021-01-01'),(6,2,'creditor',11,'2021-02-01')]},['account_id'],[[1]],'1Jan6+5=11、Feb11，两月符合，Debtor不影响；2Jan10等阈值不符合。',ans(160).replace('SUM(Transactions.amount) > Accounts.max_income','SUM(Transactions.amount) >= Accounts.max_income'),'≥把2也计可疑。')])

add(162,'(订单,产品)唯一，数量正；每订单最大值严格高于所有订单平均值的最大值，包括自己。',[
 ('自身不平衡但他单均值更高','不能只与自己平均比较。',{'OrdersDetails':[(1,1,1),(1,2,9),(2,1,10),(2,2,10),(3,1,20),(3,2,2)]},['order_id'],[[3]],'均值5/10/11，最高11；max9/10/20只有3超过11。',ans(162).replace('MAX(AVG(quantity)) OVER()','AVG(quantity)'),'订单1的max9>本均5被误加入。'),
 ('等号和单商品自限','单商品订单均=max不能自身大于；另一订单max等全局均也不符合。',{'OrdersDetails':[(1,1,10),(2,1,10),(2,2,2)]},['order_id'],[],'均10/6，全局10，max两单均10并非严格大于。',ans(162).replace('max_quantity > max_avg_quantity','max_quantity >= max_avg_quantity'),'等号使两订单错误输出。')])

add(165,'(用户,时间)唯一，DATETIME精度秒；只2020全年，其他年无记录用户排除；用户内最大完整时刻。',[
 ('年首年末秒边界与外年','Dec31最后秒算2020，Jan1算2021须排除。',{'Logins':[(1,'2020-01-01 00:00:00'),(1,'2020-12-31 23:59:59'),(1,'2021-01-01 00:00:00'),(2,'2019-12-31 23:59:59')]},['user_id','last_stamp'],[[1,'2020-12-31T23:59:59']],'1最后目标年Dec31最后秒，外年最新不计；2无2020。',ans(165).replace('WHERE YEAR(time_stamp) = 2020','WHERE YEAR(time_stamp) <= 2020'),'错误加入2019-only用户2。'),
 ('同日不同时间以及多用户','不能只MAX日期丢时刻，也不能跨用户全局MAX。',{'Logins':[(1,'2020-06-01 01:00:00'),(1,'2020-06-01 02:00:00'),(2,'2020-07-01 03:00:00')]},['user_id','last_stamp'],[[1,'2020-06-01T02:00:00'],[2,'2020-07-01T03:00:00']],'1同日02比01晚；2独立Jul03。',ans(165).replace('MAX(time_stamp)','MAX(DATE(time_stamp))'),'丢时间返回DATE不是完整stamp。')])
emit(out)
