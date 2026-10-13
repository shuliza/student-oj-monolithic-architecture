from design_helpers import PROBLEMS, case, problem, days, emit

out = []
def add(pid, review, definitions, **extra):
    out.append(problem(pid, review, [case(pid, i+2, *d) for i,d in enumerate(definitions)], **extra))

add(74, 'delivery_id唯一，每名顾客的最早order_date唯一；期望日期不早于订单日期；ID与日期顺序独立。', [
 ('首次订单与后续订单相反', '后续即时单不改变首次计划单；检验以日期而非ID定位首次。',
  {'Delivery': [(1,1,'2020-01-02','2020-01-02'),(9,1,'2020-01-01','2020-01-03'),(2,2,'2020-01-02','2020-01-02'),(8,2,'2020-01-01','2020-01-01'),(3,3,'2020-01-02','2020-01-02'),(7,3,'2020-01-01','2020-01-04')]},
  ['immediate_percentage'], [[33.33]], '3名顾客的首次订单只有顾客2即时；1/3*100=33.33。',
  "SELECT ROUND(AVG(order_date=customer_pref_delivery_date)*100,2) AS immediate_percentage FROM Delivery", '全表即时订单4/6，错得66.67。'),
 ('所有首次订单即时但后续计划', '首次全部即时应为100%，不按全部配送单分母。',
  {'Delivery': [(10,1,'2020-01-01','2020-01-01'),(11,2,'2020-01-02','2020-01-02'),(12,3,'2020-01-03','2020-01-03'),(13,1,'2020-02-01','2020-02-03')]},
  ['immediate_percentage'], [[100]], '首次即时3/3=100%，额外计划单属于顾客1后续订单。',
  "SELECT ROUND(AVG(order_date=customer_pref_delivery_date)*100,2) AS immediate_percentage FROM Delivery", '多算后续订单使比例75%。')])

pivot_columns = ['id'] + [m+'_Revenue' for m in ['Jan','Feb','Mar','Apr','May','Jun','Jul','Aug','Sep','Oct','Nov','Dec']]
add(75, '(id,month)唯一，month仅12个合法缩写；收入0和负值均未被题目禁止，缺失月份必须NULL。', [
 ('年末月份与零负收入', 'Jan零收入、Feb负收入和Dec收入均保留；不存在的月份不填0。',
  {'Department': [(1,0,'Jan'),(1,100,'Dec'),(2,-5,'Feb')]}, pivot_columns,
  [[1,0,None,None,None,None,None,None,None,None,None,None,100],[2,None,-5,None,None,None,None,None,None,None,None,None,None]],
  '部门1只有Jan=0、Dec=100；部门2只有Feb=-5；其余月份NULL。',
  PROBLEMS[75]['answer_sql'].replace('revenue, NULL', 'revenue, 0'), '条件聚合ELSE0将缺失月份错误填0。'),
 ('完整十二个月与另一个部门', '每月列位置不得混淆，不同部门分开透视。',
  {'Department': [(7,i+1,m) for i,m in enumerate(['Jan','Feb','Mar','Apr','May','Jun','Jul','Aug','Sep','Oct','Nov','Dec'])]+[(8,99,'Jan')]},
  pivot_columns, [[7,1,2,3,4,5,6,7,8,9,10,11,12],[8,99,None,None,None,None,None,None,None,None,None,None,None]],
  '部门7十二月份依次1至12；部门8仅Jan99，其他NULL。',
  PROBLEMS[75]['answer_sql'].replace('GROUP BY 1', 'GROUP BY month'), '按月份而非部门分组，得到12行而非2行。')])

tc=['month','country','trans_count','approved_count','trans_total_amount','approved_total_amount']
add(76, 'Transactions.id唯一，state为approved/declined；分组键含年和月；country未声明非NULL。', [
 ('相同月份跨年与混合状态', '同一国家跨年不得合并；declined计入总量但不计批准量。',
  {'Transactions': [(1,'US','approved',10,'2019-01-01'),(2,'US','declined',30,'2019-01-31'),(3,'US','approved',50,'2020-01-01')]}, tc,
  [['2019-01','US',2,1,40,10],['2020-01','US',1,1,50,50]], '2019JanUS两单总40批准10；2020JanUS一单50。',
  PROBLEMS[76]['answer_sql'].replace("DATE_FORMAT(trans_date, '%Y-%m')", "DATE_FORMAT(trans_date, '%m')"), '只取月份使不同年份合并。'),
 ('空国家和全拒绝国家', 'NULL国家应单独成组，全拒绝组批准数和金额为0。',
  {'Transactions': [(1,None,'approved',10,'2020-02-01'),(2,None,'declined',20,'2020-02-02'),(3,'US','declined',30,'2020-02-03')]},tc,
  [['2020-02',None,2,1,30,10],['2020-02','US',1,0,30,0]], 'NULL国家2单批准1；US全拒绝批准0但总数1总额30。',
  PROBLEMS[76]['answer_sql'].replace('FROM Transactions','FROM Transactions WHERE state=\'approved\''), '先过滤批准单，丢掉拒绝单和US组。')])

add(77, '玩家与比赛主键唯一，同场比赛球员同组；无赛玩家得分0，累计得分并列取最小player_id。', [
 ('累计分并列及无比赛小组', '一组两玩家同分取小编号；另一组无比赛也须返回小编号玩家。',
  {'Players': [(5,1),(10,1),(20,1),(30,2),(40,2)], 'Matches': [(1,10,20,2,2)]},
  ['group_id','player_id'], [[1,10],[2,30]], '组1玩家10/20各2分、5为0，取10；组2全0取30。',
  PROBLEMS[77]['answer_sql'].replace('player_id\n      )', 'player_id DESC\n      )'), '并列时错误取最大player_id。'),
 ('相同得分多场比赛不能去重', '两场相同得分应都计入累积分，UNION不能替代UNION ALL。',
  {'Players': [(1,1),(2,1),(3,1)], 'Matches': [(1,1,2,2,0),(2,1,2,2,0),(3,3,2,3,0)]},
  ['group_id','player_id'], [[1,1]], '玩家1=2+2=4，玩家3=3，玩家2=0，取1。',
  PROBLEMS[77]['answer_sql'].replace('UNION ALL','UNION'), '相同投影得分记录被去重，玩家1变2分错误输给3。')])

add(78, 'person_id和turn都是1至n且唯一；weight为正，第一人可上车；以turn决定顺序。', [
 ('累计重量恰好1000且ID顺序不同', '恰好1000可上车；不能按person_id累计。',
  {'Queue': [(1,'TooLate',1,3),(2,'First',400,1),(3,'Exact',600,2)]}, ['person_name'], [['Exact']],
  'turn1累计400，turn2累计1000，turn3累计1001；最后合格Exact。',
  PROBLEMS[78]['answer_sql'].replace('ORDER BY turn','ORDER BY person_id'), '按ID累计会错误返回First。'),
 ('第一人恰好满载', '最小可上车前缀只有第一人，后续再轻也不能上车。',
  {'Queue': [(1,'FullBus',1000,1),(2,'Light',1,2)]}, ['person_name'], [['FullBus']],
  '前缀重量1000/1001，第一人FullBus恰好满载。',
  PROBLEMS[78]['answer_sql'].replace('<= 1000','< 1000'), '严格小于门槛错误排除第一人，返回空结果。')])

cc=['month','country','approved_count','approved_amount','chargeback_count','chargeback_amount']
add(79, '交易id唯一，退单trans_id均存在且退单日期不早于原交易；退单允许针对declined；仅批准/退单事件形成结果。', [
 ('未批准交易跨月退单', '拒绝交易只在退单月贡献退单，不能要求原交易approved。',
  {'Transactions': [(1,'US','declined',30,'2020-01-01'),(2,'DE','approved',10,'2020-01-02')], 'Chargebacks': [(1,'2020-02-01')]}, cc,
  [['2020-01','DE',1,10,0,0],['2020-02','US',0,0,1,30]], 'DEJan批准10；USJan无批准无退单不输出；USFeb退单30。',
  PROBLEMS[79]['answer_sql'].replace('ON (Chargebacks.trans_id = Transactions.id)','ON (Chargebacks.trans_id = Transactions.id) WHERE Transactions.state=\'approved\''), '排除未批准交易退单，漏USFeb。'),
 ('同月批准与退单分别计数', '批准交易随后退单依然各贡献一个不同事件。',
  {'Transactions': [(1,'US','approved',50,'2020-03-01')], 'Chargebacks': [(1,'2020-03-02')]}, cc,
  [['2020-03','US',1,50,1,50]], '同月批准1单50和退单1单50，互不抵消。',
  PROBLEMS[79]['answer_sql'].replace("WHERE state = 'approved'", "WHERE state = 'approved' AND id NOT IN (SELECT trans_id FROM Chargebacks)"), '认为退单应移除原批准交易，批准金额错误为0。')])

add(80, '允许重复行；position1至500、rating1至5；rating恰好3不是劣质。', [
 ('重复结果和位置上界', '重复行仍计入平均和百分比分母；rating3边界不算劣质。',
  {'Queries': [('A','x',1,3),('A','x',1,3),('A','z',500,1),('B','y',2,2)]},
  ['query_name','quality','poor_query_percentage'], [['A',2,33.33],['B',1,100]],
  'A质量(3+3+1/500)/3=2.000666→2.00，劣质1/3→33.33；B质量1劣质100%。',
  PROBLEMS[80]['answer_sql'].replace('rating < 3','rating <= 3'), '把rating3计为劣质，A劣质比例错成100。'),
 ('先逐行比例后平均', '平均rating/position不同于总rating除总position。',
  {'Queries': [('C','one',1,3),('C','two',2,2)]}, ['query_name','quality','poor_query_percentage'], [['C',2,50]],
  '(3/1+2/2)/2=2，劣质1/2=50%。',
  PROBLEMS[80]['answer_sql'].replace('AVG(rating / position)','SUM(rating)/SUM(position)'), '用总分/总位置得5/3=1.67而非2。')])

add(81, '队和比赛id唯一；队存在、非自身对战，目标球数非负；所有队均输出，积分同分按id。', [
 ('重复比分的两场平局与无比赛队', '独立两场比赛都计分，无比赛队为0。',
  {'Teams': [(3,'Idle'),(2,'B'),(1,'A')], 'Matches': [(1,1,2,0,0),(2,1,2,0,0)]},
  ['team_id','team_name','num_points'], [[1,'A',2],[2,'B',2],[3,'Idle',0]],
  'A/B各两次平局2分，Idle0；同分按1后2。',
  PROBLEMS[81]['answer_sql'].replace('UNION ALL','UNION'), '去重相同比分投影，A/B各错成1分。'),
 ('只当客队的赢家及平局次序', '客队胜利需计3分，低分同分按id升序。',
  {'Teams': [(3,'C'),(1,'A'),(2,'B')], 'Matches': [(1,1,2,0,2),(2,3,1,0,0)]},
  ['team_id','team_name','num_points'], [[2,'B',3],[1,'A',1],[3,'C',1]],
  'B客场胜3分；A输一场平一场1分；C平一场1分，A编号更小先输出。',
  "SELECT t.team_id,t.team_name,SUM(CASE WHEN host_goals>guest_goals THEN 3 WHEN host_goals=guest_goals THEN 1 ELSE 0 END) num_points FROM Teams t LEFT JOIN Matches m ON t.team_id=m.host_team GROUP BY t.team_id ORDER BY num_points DESC,t.team_id", '只统计主场，B漏3分。')])

bad_period="WITH a AS (SELECT 'failed' state,fail_date d FROM Failed WHERE fail_date BETWEEN '2019-01-01' AND '2019-12-31' UNION ALL SELECT 'succeeded',success_date FROM Succeeded WHERE success_date BETWEEN '2019-01-01' AND '2019-12-31') SELECT state period_state,MIN(d) start_date,MAX(d) end_date FROM a GROUP BY state ORDER BY start_date"
add(82, '每日期唯一且成功失败互斥；为保证每天有任务，明确覆盖2019全年，额外测试2018/2020边界。', [
 ('全年首尾失败与跨年记录', '2019首尾两次失败不能合并，2018/2020记录必须过滤。',
  {'Failed': [('2018-12-31',),('2019-01-01',),('2019-12-31',),('2020-01-01',)], 'Succeeded': days('2019-01-02','2019-12-30')},
  ['period_state','start_date','end_date'], [['failed','2019-01-01','2019-01-01'],['succeeded','2019-01-02','2019-12-30'],['failed','2019-12-31','2019-12-31']],
  'Jan1单日失败，Jan2-Dec30连续成功，Dec31单日失败；前后外年忽略。', bad_period, '单纯按state分组会合并两次不连续失败。'),
 ('单日状态交替与长尾连续段', '短状态段和全年长尾需要分别识别。',
  {'Failed': [('2019-01-01',),('2019-01-03',)], 'Succeeded': [('2019-01-02',)]+days('2019-01-04','2019-12-31')},
  ['period_state','start_date','end_date'], [['failed','2019-01-01','2019-01-01'],['succeeded','2019-01-02','2019-01-02'],['failed','2019-01-03','2019-01-03'],['succeeded','2019-01-04','2019-12-31']],
  '前三天依次failed/succeeded/failed，Jan4-Dec31成功，四个独立区间。', bad_period, '按state分组把交替状态的不同段合并。')])

answer83=PROBLEMS[83]['answer_sql']+' ORDER BY Posts.post_id'
add(83, '帖子与评论允许重复；评论可指向已删帖且不应输出；每帖唯一评论计数，明确post_id升序。', [
 ('重复帖子、重复评论及逆序插入', '去重评论同时保留每帖独立数量，结果按post_id排序。',
  {'Submissions': [(20,None),(3,None),(20,None),(3,None),(101,20),(101,20),(102,20),(201,3)]},
  ['post_id','number_of_comments'], [[3,1],[20,2]], '帖3唯一评论201共1；帖20唯一101/102共2；3在20前。',
  answer83.replace('COUNT(DISTINCT Comments.sub_id)','COUNT(Comments.sub_id)'), '重复评论101被多计一次。'),
 ('无评论帖子和孤立评论', '空评论数量为0，指向不存在帖8的评论不产生结果。',
  {'Submissions': [(4,None),(1,None),(4,None),(99,8)]}, ['post_id','number_of_comments'], [[1,0],[4,0]],
  '存在的帖子只有1、4，均无评论；99是已删帖8评论，忽略。',
  answer83.replace('COUNT(DISTINCT Comments.sub_id)','COUNT(*)'), '左连接无匹配保留行被错计为1。')],
  referenceIssue='题意要求post_id升序，原答案没有ORDER BY，隐含执行顺序不可依赖。', proposedAnswerSql=answer83)

add(84, '价格区间复合键唯一且不重叠；出售日期均处于对应价格区间；销售可重复；产品无销量返回0。', [
 ('区间两端与未售产品', 'BETWEEN两端包含，按units加权而非简单平均，未售产品仍保留。',
  {'Prices': [(1,'2020-01-01','2020-01-02',10),(1,'2020-01-03','2020-01-04',20),(2,'2020-01-01','2020-01-04',90)], 'UnitsSold': [(1,'2020-01-01',1),(1,'2020-01-02',3),(1,'2020-01-04',1)]},
  ['product_id','average_price'], [[1,12],[2,0]], '产品1总额10*4+20*1=60，数量5，平均12；产品2无售0。',
  PROBLEMS[84]['answer_sql'].replace('UnitsSold.purchase_date BETWEEN Prices.start_date AND Prices.end_date','UnitsSold.purchase_date > Prices.start_date AND UnitsSold.purchase_date < Prices.end_date'), '排除两端销售，产品1错误为0。'),
 ('重复销售和不等数量权重', '合法重复销售都必须计入总金额和总数量。',
  {'Prices': [(7,'2020-02-01','2020-02-02',3),(7,'2020-02-03','2020-02-04',9)], 'UnitsSold': [(7,'2020-02-01',2),(7,'2020-02-01',2),(7,'2020-02-03',1)]},
  ['product_id','average_price'], [[7,4.2]], '总额3*2+3*2+9=21，总数量5，平均4.20。',
  "SELECT p.product_id,ROUND(AVG(p.price),2) average_price FROM Prices p JOIN UnitsSold s ON p.product_id=s.product_id AND s.purchase_date BETWEEN p.start_date AND p.end_date GROUP BY p.product_id", '平均售出记录价格得5而非按units加权4.2。')])

add(85, '好友与Likes组合键唯一，友谊按无向处理，无自身好友；只推荐直接朋友喜欢且用户1尚未喜欢的页面。', [
 ('反向朋友、相同推荐和已喜欢页面', '反向友谊有效，同页多人喜欢只推荐一行，自己的喜好须排除。',
  {'Friendship': [(2,1),(1,3)], 'Likes': [(1,10),(2,10),(2,20),(3,20)]},
  ['recommended_page'], [[20]], '朋友2/3均喜欢20，去重一行；10已经喜欢，排除。',
  "SELECT DISTINCT l.page_id recommended_page FROM Friendship f JOIN Likes l ON f.user2_id=l.user_id WHERE f.user1_id=1 AND l.page_id NOT IN (SELECT page_id FROM Likes WHERE user_id=1)", '仅user1_id=1方向仍有3喜欢20，此探针改为不去重验证。'),
 ('全部朋友喜好已喜欢与非朋友页面', '无新页面则为空，不推荐非朋友页面99。',
  {'Friendship': [(2,1),(1,3)], 'Likes': [(1,10),(2,10),(4,99)]},
  ['recommended_page'], [], '朋友2仅10且自己已喜欢；朋友3无Likes；4非朋友，99忽略，零行。',
  PROBLEMS[85]['answer_sql'].replace('AND UserLikes.page_id IS NULL',''), '未排除用户1自己的页面10。')])
# The first friendship case must distinguish missing reverse direction: give friend2 a unique page.
out[-1]['cases'][0]=case(85,2,'反向朋友、相同推荐和已喜欢页面','反向友谊有效，重复推荐去重，自己的喜好排除。',
 {'Friendship': [(2,1),(1,3)], 'Likes': [(1,10),(2,10),(2,20),(2,30),(3,20)]},['recommended_page'],[[20],[30]],
 '朋友2独有30且2/3共同喜欢20，两页各一行；10用户1已喜欢排除。',
 "SELECT DISTINCT l.page_id recommended_page FROM Friendship f JOIN Likes l ON f.user2_id=l.user_id WHERE f.user1_id=1 AND l.page_id NOT IN (SELECT page_id FROM Likes WHERE user_id=1)",
 '仅正向朋友3，漏掉反向朋友2独有页面30。')

add(86, 'employee_id唯一，经理均存在；CEO1向自己汇报；最长关联CEO路径为3个经理，另有自循环部门主管。', [
 ('三级汇报和隔离部门', '必须遍历允许的三级链但不包含CEO自身或独立部门。',
  {'Employees': [(1,'CEO',1),(2,'L1',1),(3,'L2',2),(4,'L3',3),(9,'OtherBoss',9),(8,'Other',9)]},
  ['employee_id'], [[2],[3],[4]], '2→1、3→2→1、4→3→2→1均命中；8/9不通CEO；1排除。',
  'SELECT employee_id FROM Employees WHERE manager_id=1 AND employee_id!=1', '只找直接下属漏3/4。'),
 ('只有CEO和不相关员工', '结果应空，CEO向自己汇报不意味着CEO被列为自己的下属。',
  {'Employees': [(1,'CEO',1),(9,'OtherBoss',9),(8,'Other',9)]}, ['employee_id'], [], '8/9只到9，不到1；CEO自身排除，零行。',
  PROBLEMS[86]['answer_sql'].replace('AND Employee.employee_id != 1',''), '未排除CEO导致错误返回1。')])

add(87, '学生ID/科目名唯一，学生姓名可重复；考试允许重复，每行代表一次；输出完整学生×科目笛卡尔积。', [
 ('同名学生与多次考试', '相同姓名不合并，重复考试逐次计数，未考科目0并排序。',
  {'Students': [(2,'Same'),(1,'Same')], 'Subjects': [('Z',),('A',)], 'Examinations': [(1,'A'),(1,'A'),(2,'Z'),(2,'Z'),(2,'Z')]},
  ['student_id','student_name','subject_name','attended_exams'], [[1,'Same','A',2],[1,'Same','Z',0],[2,'Same','A',0],[2,'Same','Z',3]],
  '学生1A2/Z0，学生2A0/Z3；按ID、科目A/Z排序。',
  PROBLEMS[87]['answer_sql'].replace('COUNT(Examinations.student_id)','COUNT(DISTINCT Examinations.student_id)'), '每个组合重复考试被错误去重为1。'),
 ('考试表完全为空', '所有学生科目组合都存在并计0。',
  {'Students': [(9,'A'),(1,'B')], 'Subjects': [('Math',),('Art',)]},
  ['student_id','student_name','subject_name','attended_exams'], [[1,'B','Art',0],[1,'B','Math',0],[9,'A','Art',0],[9,'A','Math',0]],
  '2学生×2科目=4行，各0；排序ID1后9、Art后Math。',
  PROBLEMS[87]['answer_sql'].replace('LEFT JOIN Examinations','INNER JOIN Examinations'), '内连接空考试丢掉全部组合。')])

ans88=PROBLEMS[88]['answer_sql']+' ORDER BY start_id'
add(88, 'log_id唯一，输入不保证顺序；单数字也是合法区间，明确要求按start_id升序。', [
 ('多种长度区间与逆序输入', '缺号断开、孤立点保留、按开始值排序。',
  {'Logs': [(12,),(1,),(4,),(10,),(3,),(11,)]}, ['start_id','end_id'], [[1,1],[3,4],[10,12]],
  '区间1单点、3至4双点、10至12三点，按1/3/10排序。',
  'SELECT MIN(log_id) start_id,MAX(log_id) end_id FROM Logs', '把缺号分隔的区间合成1至12。'),
 ('最小单日志', '一条日志必须产生一个起止相等的区间。',
  {'Logs': [(999,)]}, ['start_id','end_id'], [[999,999]], '唯一数字999，因此唯一闭区间999至999。',
  PROBLEMS[88]['answer_sql']+' HAVING COUNT(*)>1 ORDER BY start_id', '忽略长度1区间，错误返回零行。')],
  referenceIssue='原答案缺少题目要求的ORDER BY start_id；GROUP BY顺序不可作为排序保证。', proposedAnswerSql=ans88)

emit(out)
