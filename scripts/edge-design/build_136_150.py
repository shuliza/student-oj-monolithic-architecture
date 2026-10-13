from design_helpers import PROBLEMS, case, problem, emit
out=[]
def ans(pid): return PROBLEMS[pid]['answer_sql']
def add(pid, review, ds, **extra): out.append(problem(pid,review,[case(pid,i+2,*d) for i,d in enumerate(ds)],**extra))

rec=ans(166).replace('LEFT JOIN Likes AS FriendLikes','INNER JOIN Likes AS FriendLikes')
add(166,'好友双向；(用户,页面)唯一；不推荐自己已喜欢页面，朋友没有喜欢记录不能生成NULL页面。',[
 ('共同喜好和自己排除','共同页面计朋友数，自己喜欢排除。',{'Friendship':[(1,2),(1,3)],'Likes':[(2,10),(3,10),(1,20),(2,20)]},['user_id','page_id','friends_likes'],[[1,10,2],[3,20,1]],'1的两个朋友均喜欢10，1已有20；2从1得20但自己已有；3从1得20，计1。',rec.replace('COUNT(DISTINCT UserToFriends.friend_id)','COUNT(DISTINCT FriendLikes.page_id)'),'页面10虽唯一却由2朋友喜欢，错误计1。'),
 ('无喜欢记录朋友','空朋友喜好不能生成推荐。',{'Friendship':[(4,5),(4,6)],'Likes':[(4,30)]},['user_id','page_id','friends_likes'],[[5,30,1],[6,30,1]],'5/6各从朋友4得30；4的朋友没喜欢页面，因此4无推荐。',ans(166),'原LEFT JOIN产生用户4/NULL虚假推荐。')],referenceIssue='FriendLikes LEFT JOIN使没有喜欢记录的朋友生成NULL推荐；第二case原答案多出(4,NULL,2)。',proposedAnswerSql=rec)

salary="SELECT 'Low Salary' category,COUNT(CASE WHEN income<20000 THEN 1 END) accounts_count FROM Accounts UNION ALL SELECT 'Average Salary',COUNT(CASE WHEN income BETWEEN 20000 AND 50000 THEN 1 END) FROM Accounts UNION ALL SELECT 'High Salary',COUNT(CASE WHEN income>50000 THEN 1 END) FROM Accounts"
add(167,'account_id唯一；低于20000低薪，20000/50000属平均，空表也必须三类0；输出category小写。',[
 ('两端收入阈值','两端等号必须属于平均。',{'Accounts':[(1,19999),(2,20000),(3,50000),(4,50001)]},['category','accounts_count'],[['Low Salary',1],['Average Salary',2],['High Salary',1]],'19999低、20000与50000平均、50001高。',salary.replace('income BETWEEN 20000 AND 50000','income>20000 AND income<50000'),'排除两边界导致平均0。'),
 ('空账户表','三个类别即使无人均0。',{},['category','accounts_count'],[['Low Salary',0],['Average Salary',0],['High Salary',0]],'没有账户，每类别COUNT=0仍保留三行。',ans(167),'原SUM空表返回NULL而非0。')],referenceIssue='原首列别名Category不匹配题例category；SUM空表为NULL但要求类别数量0。',proposedAnswerSql=salary)

add(170,'注册用户唯一；确认(用户,时间)唯一，动作枚举；全用户均保留，分母请求总数，保留2位。',[
 ('三分之一及无请求','1/3需四舍五入.33，无请求用户0。',{'Signups':[(1,'2020-01-01'),(2,'2020-01-01')],'Confirmations':[(1,'2021-01-01','confirmed'),(1,'2021-01-02','timeout'),(1,'2021-01-03','timeout')]},['user_id','confirmation_rate'],[[1,.33],[2,0]],'用户1三次仅一次确认1/3=.33，用户2零请求0。',ans(170).replace('LEFT JOIN','INNER JOIN'),'漏无请求用户2。'),
 ('重复动作不同时间','同动作不同时间均计；全确认率1。',{'Signups':[(3,'2020-01-01'),(4,'2020-01-01')],'Confirmations':[(3,'2021-01-01','confirmed'),(3,'2021-01-02','confirmed'),(3,'2021-01-03','timeout'),(4,'2021-01-01','confirmed')]},['user_id','confirmation_rate'],[[3,.67],[4,1]],'用户3=2/3=.67，用户4=1。',ans(170).replace("AVG(Confirmations.action = 'confirmed')","AVG(Confirmations.action = 'timeout')"),'把超时作为成功变.33/0。')])

add(171,'只按请求时间，action不影响；精确24小时包含，24小时1秒排除；每用户只一次。',[
 ('24小时及多一秒','秒级边界。',{'Signups':[(1,'2020-01-01'),(2,'2020-01-01')],'Confirmations':[(1,'2021-01-01 00:00:00','timeout'),(1,'2021-01-02 00:00:00','confirmed'),(2,'2021-01-01 00:00:00','confirmed'),(2,'2021-01-02 00:00:01','confirmed')]},['user_id'],[[1]],'1差86400秒符合，2差86401秒不符合。',ans(171).replace('timestamp_diff <=','timestamp_diff <'),'漏恰好24小时用户。'),
 ('多个短窗口去重','三个请求两个符合窗口仅返回一次。',{'Signups':[(3,'2020-01-01'),(4,'2020-01-01')],'Confirmations':[(3,'2021-01-01','timeout'),(3,'2021-01-01 01:00:00','timeout'),(3,'2021-01-01 02:00:00','timeout'),(4,'2021-01-01','confirmed')]},['user_id'],[[3]],'3两相邻请求相差1小时但用户只一行；4仅一条。',ans(171).replace('SELECT DISTINCT user_id','SELECT user_id'),'用户3重复两次。')])

add(173,'(用户,关注者)唯一；只小ID在前，所有最大共同粉丝数的并列对均返回。',[
 ('三对并列最大','同一个共同关注者使三对都并列。',{'Relations':[(1,9),(2,9),(3,9)]},['user1_id','user2_id'],[[1,2],[1,3],[2,3]],'每对共同集合均{9}数量1，全部三对。',ans(173).replace('RANK()','ROW_NUMBER()'),'ROW_NUMBER只保留一对。'),
 ('独有粉丝不增加共同数','1/3共同2个高于其他对1个。',{'Relations':[(1,10),(1,11),(1,12),(2,10),(2,13),(3,10),(3,11)]},['user1_id','user2_id'],[[1,3]],'1/3={10,11}2；1/2和2/3={10}1。',ans(173).replace('ORDER BY COUNT(User1.follower_id) DESC','ORDER BY COUNT(User1.follower_id) ASC'),'按最少共同粉丝返回另外两对。')])

add(174,'两表各ID唯一；缺少另一表记录的ID按升序返回；零薪水是完整信息。',[
 ('两侧孤立ID与零薪水','零不表示薪水缺失。',{'Employees':[(9,'a'),(3,'b')],'Salaries':[(1,5),(3,0)]},['employee_id'],[[1],[9]],'1缺姓名表，9缺薪水表；3姓名薪水齐且薪水0。',ans(174).replace('Salaries.salary IS NULL','Salaries.salary IS NULL OR Salaries.salary=0'),'错误加入完整员工3。'),
 ('一侧全空与非连续ID','薪水表空，所有姓名表ID应升序。',{'Employees':[(20,'b'),(2,'a')]},['employee_id'],[[2],[20]],'2/20均无薪水，按2/20输出。',ans(174).replace('LEFT JOIN','INNER JOIN'),'两侧inner join全空。')])

add(175,'电话复合唯一；来去双向统计，按每人每日期首尾，单电话符合，用户去重。',[
 ('中间异人不影响首尾','1首尾均2，中间3，不要求一天只和一人通话。',{'Calls':[(1,2,'2021-01-01 01:00:00'),(1,3,'2021-01-01 02:00:00'),(2,1,'2021-01-01 03:00:00')]},['user_id'],[[1],[2],[3]],'1首尾2；2首尾1；3仅一电话所以也符合。',ans(175).replace('WHERE rank_asc = 1 OR rank_desc = 1','WHERE 1=1'),'错误把中间联系人也算，漏用户1。'),
 ('跨日期独立和接听者','一个电话的接听者必须算，两天分别判断不能跨天。',{'Calls':[(1,2,'2021-01-01 01:00:00'),(1,3,'2021-01-02 01:00:00')]},['user_id'],[[1],[2],[3]],'1两天各只有一电话均符合；2/3接听唯一电话也符合。',ans(175).replace('PARTITION BY caller_id, DATE(call_time)','PARTITION BY caller_id').replace('GROUP BY caller_id, `date`','GROUP BY caller_id'),'跨天混排使1首尾联系人2/3不一致。')])

add(176,'经理ID可NULL，不视为离职；离职经理指ID不在表且薪水严格小于30000；按ID排序。',[
 ('30000与无上级边界','只有低于阈值且有缺失经理的人返回。',{'Employees':[(3,'a',99,30000),(2,'b',99,29999),(1,'c',None,1)]},['employee_id'],[[2]],'2缺99经理且29999；3等30000排除，1无经理排除。',ans(176).replace('Employee.salary < 30000','Employee.salary <= 30000'),'错误包括等额员工3。'),
 ('仍在职经理与离职链','低薪员工的上级仍存在时不能返回，经理自身上级缺失时可返回。',{'Employees':[(1,'a',2,1),(2,'b',99,2),(5,'c',99,3)]},['employee_id'],[[2],[5]],'1经理2仍在；2/5经理99缺失。',ans(176).replace('AND Manager.employee_id IS NULL','AND Manager.employee_id IS NOT NULL'),'返回1而非2/5。')])

add(177,'Exam分数唯一，学生数单调不增；capacity等于学生数也可，满足中最低分；无匹配-1。',[
 ('容量等号及人数平台','人数相同多个分数选最低。',{'Schools':[(1,10),(2,9),(3,2)],'Exam':[(50,10),(60,10),(70,3)]},['school_id','score'],[[1,50],[2,70],[3,-1]],'容量10可50/60/70取50；9只能70；2均不够。',ans(177).replace('capacity >= student_count','capacity > student_count'),'容量10排除50/60错误70。'),
 ('考试表空','缺少任何成绩数据所有学校-1。',{'Schools':[(1,0),(2,100)]},['school_id','score'],[[1,-1],[2,-1]],'没有可选Exam score，无论容量均-1。',ans(177).replace('LEFT JOIN','INNER JOIN'),'学校全部漏掉。')])

grid=[[p,e,0] for p in ['Android','IOS','Web'] for e in ['Reading','Sports','Programming']]
add(178,'实验ID唯一；三平台三类型九组合全部输出，未发生0；不同ID相同组合均计。',[
 ('重复组合与零组合','Android/Reading两个独立实验，另七组合0。',{'Experiments':[(1,'Android','Reading'),(2,'Android','Reading'),(3,'Web','Sports')]},['platform','experiment_name','num_experiments'],[[p,e,2 if (p,e)==('Android','Reading') else 1 if (p,e)==('Web','Sports') else 0] for p,e,_ in grid],'Android Reading=2，Web Sports=1，剩余7个0。',ans(178).replace('COUNT(experiment_id)','COUNT(*)'),'LEFT JOIN空组合占位行被计1。'),
 ('实验全空','九组合均0仍完整输出。',{},['platform','experiment_name','num_experiments'],grid,'三平台×三实验=9组合，每组合无实验0。',ans(178).replace('LEFT JOIN Experiments','INNER JOIN Experiments'),'inner join返回空而非9行。')])

add(179,'预算70000，优先低薪高级后低薪初级；薪水可相同；每类别包括0人数。',[
 ('恰好耗尽预算与同薪','高级两个同薪各35000恰好总70000。',{'Candidates':[(1,'Senior',35000),(2,'Senior',35000),(3,'Junior',1)]},['experience','accepted_candidates'],[['Senior',2],['Junior',0]],'两高级70000全招，初级剩0不招。',ans(179).replace('accumulated_salary <= 70000','accumulated_salary < 70000'),'漏第二高级且错误剩预算。'),
 ('高级均不可支付','高级80000不招，初级两人总70000可招。',{'Candidates':[(1,'Senior',80000),(2,'Junior',30000),(3,'Junior',40000)]},['experience','accepted_candidates'],[['Senior',0],['Junior',2]],'无高级，全部70000可用于两初级。',ans(179).replace('IFNULL(MAX(accumulated_salary), 0)','MAX(accumulated_salary)'),'无高级时余额NULL漏初级。')])

add(180,'预算70000，薪水全局唯一；先低薪高级，再初级；输出具体ID。',[
 ('高级恰好总预算','两高级薪水30000/40000正好70000。',{'Candidates':[(9,'Senior',40000),(2,'Senior',30000),(5,'Junior',1)]},['employee_id'],[[2],[9]],'高级按30000/40000招ID2/9，余额0。',ans(180).replace('accumulated_salary <= 70000','accumulated_salary < 70000'),'漏9并多招低薪初级。'),
 ('余额正好招初级','高级50000后余20000，初级9000+11000恰好用完。',{'Candidates':[(1,'Senior',50000),(2,'Senior',60000),(3,'Junior',9000),(4,'Junior',11000)]},['employee_id'],[[1],[3],[4]],'高级仅1，剩20000可招3/4总20000。',ans(180).replace('Juniors.accumulated_salary <=','Juniors.accumulated_salary <'),'漏初级4的等额累计。')])

add(181,'订阅start<end，2021有覆盖即计资格；只排除2021会话，外年会话不影响。',[
 ('年边界订阅与外年会话','2021首日结束或末日开始都覆盖目标年。',{'Subscriptions':[(1,'2020-01-01','2021-01-01'),(2,'2021-12-31','2022-01-01'),(3,'2019-01-01','2020-12-31')],'Streams':[(1,1,'2020-12-31'),(2,2,'2022-01-01')]},['accounts_count'],[[2]],'1/2有2021覆盖且2021无流量；3未覆盖。',ans(181).replace('AND YEAR(Streams.stream_date) = 2021',''),'外年会话错误排除1/2。'),
 ('2021会话排除及多会话','有2021任一会话排除，无会话覆盖者计一次。',{'Subscriptions':[(1,'2021-01-01','2021-12-31'),(2,'2020-01-01','2022-01-01'),(3,'2020-01-01','2022-01-01')],'Streams':[(1,1,'2021-01-01'),(2,1,'2021-12-31')]},['accounts_count'],[[2]],'1有目标年会话排除，2/3无会话保留，所以2账户。',ans(181).replace('NOT EXISTS','EXISTS'),'EXISTS错误计有流量者，仅1账户。')])

add(182,'喜欢率严格<60%，结果升序；票数非负，case使用正总票数。',[
 ('60%严格边界','3/5等60%排除，2/5和0/1入选。',{'Problems':[(9,3,2),(7,2,3),(1,0,1)]},['problem_id'],[[1],[7]],'1为0%，7为40%，9等60%不低于。',ans(182).replace('< 0.6','<= 0.6'),'错误包括9。'),
 ('接近阈值勿先舍入','59/99略低60%即使两位近似也要用原比例比较。',{'Problems':[(10,59,40),(2,61,40),(3,3,0)]},['problem_id'],[[10]],'59/99≈.59596低60%；61/101≈.60396和1都不低。',ans(182).replace('likes / (likes + dislikes)','ROUND(likes / (likes + dislikes), 2)'),'把.59596先ROUND为.60漏10。')])

add(183,'候选ID唯一，round复合唯一；至少2年且轮次总分严格>15；无轮次不能入选。',[
 ('经验及15分阈值','2年16分入选，2年15分及1年16分排除。',{'Candidates':[(1,'a',2,10),(2,'b',2,20),(3,'c',1,30)],'Rounds':[(10,1,8),(10,2,8),(20,1,7),(20,2,8),(30,1,8),(30,2,8)]},['candidate_id'],[[1]],'1总16经验2符合；2等15不符合；3经验1不够。',ans(183).replace('SUM(Rounds.score) > 15','SUM(Rounds.score) >= 15'),'错误加入2。'),
 ('相同轮分仍逐轮累计','两轮8分各算，总16；没有轮次候选排除。',{'Candidates':[(4,'same',2,40),(5,'idle',10,50)],'Rounds':[(40,1,8),(40,2,8)]},['candidate_id'],[[4]],'4两独立轮次总16达标，5无面试记录。',ans(183).replace('SUM(Rounds.score)','SUM(DISTINCT Rounds.score)'),'去重相同分数后仅8，漏4。')])
emit(out)
