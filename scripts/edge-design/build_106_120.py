from design_helpers import PROBLEMS,case,problem,emit
out=[]
def add(pid,review,ds,**extra): out.append(problem(pid,review,[case(pid,i+2,*d) for i,d in enumerate(ds)],**extra))
def ans(pid): return PROBLEMS[pid]['answer_sql']

add(127,'visit_id和transaction_id唯一；同客户可多次访问，一次访问可多笔交易，交易金额0也算发生交易。',[
 ('多笔交易与多次未交易','按未交易访问计数，不按客户全有/全无。',{'Visits':[(1,1),(2,1),(3,1),(4,2)],'Transactions':[(1,1,1),(2,1,2),(3,4,0)]},['customer_id','count_no_trans'],[[1,2]],'客户1访问2/3无交易共2，客户2访问4金额0但有交易不输出。',ans(127).replace('Transactions.transaction_id IS NULL','Transactions.amount IS NULL OR Transactions.amount=0'),'零金额交易被误判无交易。'),
 ('交易空表与非连续访问ID','所有访问均未交易，应按客户累计。',{'Visits':[(10,2),(90,2),(100,3)]},['customer_id','count_no_trans'],[[2,2],[3,1]],'客户2两次，客户3一次。',ans(127).replace('LEFT JOIN','INNER JOIN'),'内连接丢所有未交易访问。')])

add(128,'账户及交易ID唯一，姓名唯一；金额正负表示存取，起始0；余额严格>10000。',[
 ('恰好阈值及负数扣款','净余额不是存款累计，10000不符合。',{'Users':[(1,'exact'),(2,'net'),(3,'high')],'Transactions':[(1,1,10000,'2020-01-01'),(2,2,15000,'2020-01-01'),(3,2,-6000,'2020-01-02'),(4,3,10001,'2020-01-01')]},['name','balance'],[['high',10001]],'exact10000不大于，net9000，high10001唯一符合。',ans(128).replace('balance > 10000','balance >= 10000'),'包含阈值等号误收exact。'),
 ('重复金额与无交易用户','相同金额独立交易都计入。',{'Users':[(1,'twice'),(2,'idle')],'Transactions':[(1,1,6000,'2020-01-01'),(2,1,6000,'2020-01-02')]},['name','balance'],[['twice',12000]],'twice两次6000合12000；idle0。',ans(128).replace('SUM(amount)','SUM(DISTINCT amount)'),'去重金额错得6000漏账户。')])

add(129,'ID唯一，同顾客同商品同日最多一单；不同日可重复；并列最频繁商品全部输出，无订单客户不输出。',[
 ('最频商品并列','每顾客最高次数存在并列，不得只返回一个。',{'Customers':[(1,'a'),(2,'idle')],'Products':[(1,'x',1),(2,'y',1),(3,'z',1)],'Orders':[(1,'2020-01-01',1,1),(2,'2020-01-02',1,1),(3,'2020-01-01',1,2),(4,'2020-01-02',1,2),(5,'2020-01-01',1,3)]},['customer_id','product_id','product_name'],[[1,1,'x'],[1,2,'y']],'x2/y2最高，z1不输出，idle无单。',ans(129).replace('RANK()','ROW_NUMBER()'),'只留并列第一的一种商品。'),
 ('每顾客独立频率','不能以全局商品销量替代客户局部频率。',{'Customers':[(1,'a'),(2,'b')],'Products':[(1,'x',1),(2,'y',1)],'Orders':[(1,'2020-01-01',1,1),(2,'2020-01-02',1,1),(3,'2020-01-03',1,1),(4,'2020-01-01',2,2)]},['customer_id','product_id','product_name'],[[1,1,'x'],[2,2,'y']],'a的x3，b的y1各为其最高。',ans(129).replace('PARTITION BY Orders.customer_id',''),'全局排行漏b。')])

add(130,'订单及卖家客户ID唯一；仅2020销量判断，零订单卖家也输出，姓名升序。',[
 ('跨年边界和零成本交易','2020Jan1/Dec31均属于2020，2019/2021不算。',{'Customer':[(1,'buyer')],'Seller':[(1,'z'),(2,'a'),(3,'b')],'Orders':[(1,'2019-12-31',1,1,1),(2,'2021-01-01',1,1,1),(3,'2020-01-01',0,1,3)]},['seller_name'],[['a'],['z']],'a从未售出，z只在外年售出，b零成本也是2020交易。',ans(130).replace('AND YEAR(Orders.sale_date) = 2020',''),'不限定年份错误排除z。'),
 ('只有目标年末交易与从未卖出','有2020Dec31交易即排除，两个空记录卖家姓名排序。',{'Customer':[(1,'buyer')],'Seller':[(1,'c'),(2,'b'),(3,'a')],'Orders':[(1,'2020-12-31',1,1,1)]},['seller_name'],[['a'],['b']],'c年末有售出；a/b无记录。',ans(130).replace('LEFT JOIN','INNER JOIN'),'内连接无法找从未卖出者。')])

add(131,'customer_id唯一且1至最大≤100；缺失只限1..max，不超上界。',[
 ('最大上界100大空洞','覆盖ID2到99且不能只检查相邻原记录。',{'Customers':[(1,'a'),(100,'b')]},['ids'],[[i] for i in range(2,100)],'1/100存在；中间98个ID2..99按升序。',ans(131).replace('SELECT id + 1','SELECT id + 2'),'按2递增漏全部偶数。'),
 ('起始ID1缺失','区间从1开始而不是最小实际ID。',{'Customers':[(3,'a'),(5,'b')]},['ids'],[[1],[2],[4]],'1..5中存在3/5，仅1/2/4缺失。',ans(131).replace('SELECT 1 AS id','SELECT (SELECT MIN(customer_id) FROM Customers) AS id'),'从最小实际3开始漏1/2。')])

add(132,'每校ID和姓名各唯一；跨学校同ID/同名允许，如题例，三成员所有ID及姓名两两不同。',[
 ('姓名碰撞但ID不同','所有ID不同仍要检查每对姓名。',{'SchoolA':[(1,'x'),(2,'a')],'SchoolB':[(3,'b')],'SchoolC':[(4,'x'),(5,'c')]},['member_A','member_B','member_C'],[['x','b','c'],['a','b','x'],['a','b','c']],'2*1*2四组合，只x/b/x同名排除，三组合法。',ans(132).replace('AND SchoolA.student_name != SchoolC.student_name',''),'漏A/C同名检查，多x/b/x。'),
 ('ID碰撞但姓名不同','三对ID约束分别生效。',{'SchoolA':[(1,'a')],'SchoolB':[(2,'b')],'SchoolC':[(1,'c'),(2,'d'),(3,'e')]},['member_A','member_B','member_C'],[['a','b','e']],'c同AID1，d同BID2，只eID3有效。',ans(132).replace('AND SchoolB.student_id != SchoolC.student_id',''),'漏B/C同ID检查，多a/b/d。')])

add(133,'用户ID和注册(赛事,用户)唯一，百分率分母全部用户；两位四舍五入，百分率降序并列赛事ID升序。',[
 ('三分之一和并列赛事','未报名用户仍计分母，同百分率按赛事ID。',{'Users':[(1,'a'),(2,'b'),(3,'c')],'Register':[(9,1),(2,2),(7,1),(7,2)]},['contest_id','percentage'],[[7,66.67],[2,33.33],[9,33.33]],'全3用户；7两人66.67，2/9各一人33.33，2先9。',ans(133).replace('SELECT COUNT(*)\n      FROM Users','SELECT COUNT(DISTINCT user_id) FROM Register'),'按报名者2作分母错误100/50。'),
 ('全报名与四分之一','100%和25%必须保留乘100。',{'Users':[(1,'a'),(2,'b'),(3,'c'),(4,'d')],'Register':[(1,1),(1,2),(1,3),(1,4),(2,1)]},['contest_id','percentage'],[[1,100],[2,25]],'1全部4/4，2一人1/4。',ans(133).replace('COUNT(user_id) * 100','COUNT(user_id)'),'漏百分率乘100得1/0.25。')])

add(134,'司机/行程ID唯一，接单行程必须存在且接单日已入职；报告全年12月，司机累积到月底，接单次数而非不同司机。',[
 ('年/月边界及同司机多接单','累积司机含2019、月底当日和下月首日；拒单不计。',{'Drivers':[(1,'2019-01-01'),(2,'2020-01-31'),(3,'2020-02-01'),(4,'2021-01-01')],'Rides':[(1,1,'2020-01-31'),(2,2,'2020-01-31'),(3,3,'2020-02-01'),(4,4,'2020-01-01'),(5,5,'2019-12-31')],'AcceptedRides':[(1,1,1,1),(2,1,1,1),(3,3,1,1),(5,1,1,1)]},['month','active_drivers','accepted_rides'],[[1,2,2],[2,3,1]]+[[m,3,0] for m in range(3,13)],'Jan旧司机及Jan31司机共2、接单2；Feb起3人、Feb接单1，其余0，外年和拒单排除。',ans(134).replace('SELECT COUNT(*)\n    FROM AcceptedRides','SELECT COUNT(DISTINCT driver_id) FROM AcceptedRides'),'同司机Jan两单被计1。'),
 ('晚至年末入职且全年无单','无活动月份仍有完整12行。',{'Drivers':[(1,'2020-12-31')]},['month','active_drivers','accepted_rides'],[[m,0,0] for m in range(1,12)]+[[12,1,0]],'Jan-Nov无司机0；Dec31入职在Dec末计1，全无接单。',ans(134).replace("MONTH(Drivers.join_date) <= Calendar.month","MONTH(Drivers.join_date) >= Calendar.month"),'方向反了把Dec加入者算全年。')])

add(135,'与Hopper I相同合法约束；工作比例分子为当月接单不同司机，分母月底累积司机，0分母返回0。',[
 ('同司机重复接单与分母累积','Jan3司机1工作=33.33，Feb4司机2工作=50。',{'Drivers':[(1,'2019-01-01'),(2,'2019-01-01'),(3,'2019-01-01'),(4,'2020-02-01')],'Rides':[(1,1,'2020-01-01'),(2,1,'2020-01-02'),(3,1,'2020-02-01'),(4,1,'2020-02-02')],'AcceptedRides':[(1,1,1,1),(2,1,1,1),(3,1,1,1),(4,4,1,1)]},['month','working_percentage'],[[1,33.33],[2,50]]+[[m,0] for m in range(3,13)],'Jan工作1/3，Feb工作1及4共2/4，后续无工作0。',ans(135).replace('COUNT(DISTINCT AcceptedRides.driver_id)','COUNT(AcceptedRides.driver_id)'),'Jan两接单同司机被算2/3。'),
 ('全年的分母为零','仅2021入职，2020每月0且不能返回NULL。',{'Drivers':[(1,'2021-01-01')]},['month','working_percentage'],[[m,0] for m in range(1,13)],'2020无司机无接单，各月0。',ans(135).replace('    0\n  ) AS working_percentage','    -1\n  ) AS working_percentage'),'零分母异常默认-1错误。')])

add(136,'司机/行程ID唯一接单引用合法；2020Jan-Mar至Oct-Dec10窗口，各月总量除固定3而非订单数/有单月。',[
 ('多单月份和空月及外年','Jan两单及Mar、Dec独单，固定三月除数。',{'Drivers':[(1,'2018-01-01')],'Rides':[(1,1,'2020-01-01'),(2,1,'2020-01-02'),(3,1,'2020-03-31'),(4,1,'2020-12-31'),(5,1,'2019-01-01')],'AcceptedRides':[(1,1,3,6),(2,1,6,9),(3,1,12,3),(4,1,30,60),(5,1,300,300)]},['month','average_ride_distance','average_ride_duration'],[[1,7,6],[2,4,1],[3,4,1]]+[[m,0,0] for m in range(4,10)]+[[10,10,20]],'Jan9/15、Mar12/3、Dec30/60；窗口1合21/18除3，2/3只有Mar；4..9零；10含Dec。',ans(136).replace(') / 3,',') / 2,'),'除2使固定三月平均全部错。'),
 ('只有年末窗口边界与小数舍入','Nov值1/2覆盖窗口9/10，零月需留。',{'Drivers':[(1,'2019-01-01')],'Rides':[(1,1,'2020-11-30')],'AcceptedRides':[(1,1,1,2)]},['month','average_ride_distance','average_ride_duration'],[[m,0,0] for m in range(1,9)]+[[9,0.33,0.67],[10,0.33,0.67]],'Nov只在Sep-Nov和Oct-Dec两个窗口，1/3=.33、2/3=.67。',ans(136).replace('      2\n', '      0\n'),'整数舍入错误变0/1。')],referenceIssue='原答案输出列名MONTH大写而题例要求month；数据值正确，仅规范输出别名。',proposedAnswerSql=ans(136).replace('Calendar.month - 1 AS MONTH','Calendar.month - 1 AS month'))

add(137,'(机器,进程,类型)唯一，每机器相同进程数，每进程有start/end且start<end；浮点秒数平均保留3位。',[
 ('两机器复用进程ID','配对必须同时依据机器及进程，不能跨机器混配。',{'Activity':[(1,1,'start',0),(1,1,'end',1),(2,1,'start',10),(2,1,'end',14)]},['machine_id','processing_time'],[[1,1],[2,4]],'机器1耗时1，机器2耗时4。',ans(137).replace('USING (machine_id, process_id)','USING (process_id)'),'跨机器匹配变机器1平均7.5、机器2负2.5。'),
 ('多个并发进程与舍入','两个进程分开配对，平均不是最大结束减最小开始。',{'Activity':[(1,1,'start',0.25),(1,1,'end',0.875),(1,2,'start',4),(1,2,'end',5)]},['machine_id','processing_time'],[[1,0.813]],'耗时.625和1，均.8125保留三位.813。',ans(137).replace('AVG(EndActivity.timestamp - StartActivity.timestamp)','MAX(EndActivity.timestamp)-MIN(StartActivity.timestamp)'),'跨度5-.25=4.75不是平均。')],referenceIssue='FLOAT上的MySQL ROUND使用近似数舍入，精确.8125实际返回.812，与题意四舍五入.813不符；转高精度DECIMAL后聚合舍入。',proposedAnswerSql=ans(137).replace('AVG(EndActivity.timestamp - StartActivity.timestamp)','AVG(CAST(EndActivity.timestamp - StartActivity.timestamp AS DECIMAL(20,9)))'))

add(139,'产品/发票ID唯一，产品名称唯一小写英文字母；所有产品输出，无发票四项0，按名称。',[
 ('无发票产品及多项不同金额','四列独立求和，缺失产品不可掉。',{'Product':[(1,'z'),(2,'a')],'Invoice':[(1,1,1,2,3,4),(2,1,5,6,7,8)]},['name','rest','paid','canceled','refunded'],[['a',0,0,0,0],['z',6,8,10,12]],'a无发票四0，z逐列1+5/2+6/3+7/4+8。',ans(139).replace('LEFT JOIN','INNER JOIN'),'漏无发票a。'),
 ('相同金额不同发票不得去重','金额非唯一，计每张发票，零项保留。',{'Product':[(1,'a')],'Invoice':[(1,1,7,0,2,1),(2,1,7,0,2,1)]},['name','rest','paid','canceled','refunded'],[['a',14,0,4,2]],'两张相同独立发票每列加两次。',ans(139).replace('SUM(Invoice.rest)','SUM(DISTINCT Invoice.rest)'),'rest错误只有7。')])

add(141,'无主键可重复；名称小写，每(日期,产品)独立统计去重lead和partner各自集合。',[
 ('重复行与独立去重集合','不同lead数和partner数不必一致。',{'DailySales':[('2020-01-01','a',1,1),('2020-01-01','a',1,1),('2020-01-01','a',1,2),('2020-01-01','a',2,3)]},['date_id','make_name','unique_leads','unique_partners'],[['2020-01-01','a',2,3]],'lead{1,2}2，partner{1,2,3}3，重复无影响。',ans(141).replace('COUNT(DISTINCT lead_id)','COUNT(lead_id)'),'重复及同lead多partner错计lead4。'),
 ('日期产品双分组','同产品跨日不能合并，同日不同产品独立。',{'DailySales':[('2020-01-01','a',1,1),('2020-01-02','a',2,2),('2020-01-01','b',3,3)]},['date_id','make_name','unique_leads','unique_partners'],[['2020-01-01','a',1,1],['2020-01-02','a',1,1],['2020-01-01','b',1,1]],'三个日期产品组合各一lead/partner。',ans(141).replace('GROUP BY 1, 2','GROUP BY 2'),'忽略日期a两日被合成2/2。')])

add(142,'无主键允许重复独立通话，双方不同；无向配对用小ID在前，每次都累计。',[
 ('双向和完全重复通话','双向归一，重复通话不得DISTINCT。',{'Calls':[(2,1,3),(1,2,3),(2,1,3),(3,1,9)]},['person1','person2','call_count','total_duration'],[[1,2,3,9],[1,3,1,9]],'1/2三通各3合9，1/3一通9。',ans(142).replace('SUM(duration)','SUM(DISTINCT duration)'),'1/2三次相同3被去重只3。'),
 ('全部高ID作为呼叫者','只筛from<to会错丢所有数据。',{'Calls':[(9,2,5),(9,2,7),(8,3,1)]},['person1','person2','call_count','total_duration'],[[2,9,2,12],[3,8,1,1]],'9向2两通12，8向3一通1，输出较小ID在前。',ans(142).replace('GROUP BY 1, 2','WHERE from_id<to_id GROUP BY 1, 2'),'过滤方向丢所有高向低通话。')])

add(143,'访问可重复；固定今天2021Jan1，访问不晚于今天；各用户相邻日含末次至今天求最大，按用户ID。',[
 ('重复日期与末次空档最大','重复访问造成0空档但不影响最大；末次到今天应算。',{'UserVisits':[(2,'2020-12-31'),(1,'2020-12-01'),(1,'2020-12-01'),(1,'2020-12-02')]},['user_id','biggest_window'],[[1,30],[2,1]],'用户1重复0、Dec1-2为1、Dec2-Jan1为30最大；用户2为1。',ans(143).replace("LEAD(visit_date, 1, '2021-01-01')","LEAD(visit_date)"),'缺尾部today默认漏最大末次空档。'),
 ('跨闰年大间隔与当天访问','闰日计算真实日差，零间隔用户仍输出。',{'UserVisits':[(1,'2020-02-28'),(1,'2020-03-01'),(1,'2020-12-31'),(2,'2021-01-01')]},['user_id','biggest_window'],[[1,305],[2,0]],'Feb28-Mar1含闰日2天；Mar1-Dec31为305最大；用户2当天0。',ans(143).replace('MAX(`window`)','MIN(`window`)'),'最小间隔1/0替代最大305/0。')])
emit(out)
