from design_helpers import PROBLEMS,case,problem,emit
out=[]
def ans(pid): return PROBLEMS[pid]['answer_sql']
def add(pid,r,ds,**extra): out.append(problem(pid,r,[case(pid,i+2,*d) for i,d in enumerate(ds)],**extra))

add(277,'交易ID唯一，按产品年累计；上一日历年缺失NULL，不用上一记录年；增长百分率两位，产品/年排序。',[
 ('缺年不得跨年比较','2020到2022中间缺2021。',{'user_transactions':[(1,1,100,'2020-01-01'),(2,1,200,'2022-01-01'),(3,2,50,'2021-01-01'),(4,2,25,'2022-01-01')]},['year','product_id','curr_year_spend','prev_year_spend','yoy_rate'],[[2020,1,100,None,None],[2022,1,200,None,None],[2021,2,50,None,None],[2022,2,25,50,-50]],'1的2022没有2021所以NULL；2的2022=(25-50)/50=-50%。',ans(277).replace('CurrYear.year - 1 = PrevYear.year','CurrYear.year - 2 = PrevYear.year'),'错误跨2年比较1且漏产品2相邻年。'),
 ('同年多交易及不变','同年各笔累计，不按单笔同比。',{'user_transactions':[(1,5,60,'2020-01-01'),(2,5,40,'2020-12-31'),(3,5,100,'2021-01-01'),(4,5,125,'2022-01-01')]},['year','product_id','curr_year_spend','prev_year_spend','yoy_rate'],[[2020,5,100,None,None],[2021,5,100,100,0],[2022,5,125,100,25]],'2020合100，2021也是100增长0，2022增加25%。',ans(277).replace('SUM(spend) AS spend','MAX(spend) AS spend'),'2020错为60且2021增长率66.67。')])

add(278,'交易ID唯一，每日奇偶金额分别相加，缺失类型0；同额独立交易不去重；日期升序。',[
 ('零金额与缺奇数','零偶数但总和0；只偶数日奇数和0。',{'transactions':[(1,0,'2024-01-02'),(2,2,'2024-01-02'),(3,3,'2024-01-01')]},['transaction_date','odd_sum','even_sum'],[['2024-01-01',3,0],['2024-01-02',0,2]],'Jan1仅奇3，Jan2偶0+2=2，另一类型0。',ans(278).replace('amount % 2 = 1','amount % 2 = 0'),'奇数列错误变偶数和。'),
 ('相同金额均计入','同一天两笔3和两笔4分别累计6/8。',{'transactions':[(1,3,'2024-01-01'),(2,3,'2024-01-01'),(3,4,'2024-01-01'),(4,4,'2024-01-01')]},['transaction_date','odd_sum','even_sum'],[['2024-01-01',6,8]],'两笔奇3合6，两笔偶4合8。',ans(278).replace('SUM(IF','SUM(DISTINCT IF'),'distinct去重相同金额错3/4。')])

add(280,'唯一CEO经理NULL，层级无环且员工ID唯一；差额相对CEO不是直属上级；level/ID排序。',[
 ('三级及同薪CEO','递归包括间接下属并计算相对CEO。',{'Employees':[(9,'ceo',None,100),(3,'direct',9,80),(1,'middle',3,60),(2,'leaf',1,100)]},['subordinate_id','subordinate_name','hierarchy_level','salary_difference'],[[3,'direct',1,-20],[1,'middle',2,-40],[2,'leaf',3,0]],'CEO100，3/1/2分别级1/2/3差-20/-40/0。',ans(280).replace('EmployeeHierarchy.salary - Ceo.salary','Ceo.salary - EmployeeHierarchy.salary'),'差额正负反向。'),
 ('并列层级按ID','同层员工ID排序且高于CEO薪资差为正。',{'Employees':[(10,'ceo',None,50),(9,'b',10,60),(2,'a',10,40)]},['subordinate_id','subordinate_name','hierarchy_level','salary_difference'],[[2,'a',1,-10],[9,'b',1,10]],'两直接下属2/9升序，薪水40/60与CEO50差-10/+10。',ans(280).replace('ORDER BY hierarchy_level, employee_id','ORDER BY hierarchy_level, employee_id DESC'),'同层排序反向。')])

add(283,'(员工,start)唯一，start<end；严格交叠不含首尾相接，每对一次；无重叠员工不输出。',[
 ('刚好相接不重叠','08..09与09..10只是相接。',{'EmployeeShifts':[(1,'08:00:00','09:00:00'),(1,'09:00:00','10:00:00'),(2,'08:00:00','10:00:00'),(2,'09:00:00','11:00:00')]},['employee_id','overlapping_shifts'],[[2,1]],'员工1无交集，员工2重叠09..10一对。',ans(283).replace('Shift2.start_time < Shift1.end_time','Shift2.start_time <= Shift1.end_time'),'错误包括相接员工1。'),
 ('包含关系三对','大区间包两个小区间且小区间相交，共三对。',{'EmployeeShifts':[(3,'08:00:00','18:00:00'),(3,'09:00:00','12:00:00'),(3,'11:00:00','13:00:00')]},['employee_id','overlapping_shifts'],[[3,3]],'三两组合均重叠，3对。',ans(283).replace('Shift1.start_time < Shift2.start_time','Shift1.start_time <= Shift2.start_time'),'包含自己匹配多3对，总6。')])

add(285,'候选(人,技能)唯一，项目技能唯一，熟练/重要性1..5；所有必需技能具备，100加10减5，分并列最小ID。',[
 ('缺技能不能候选','高熟练单技能不足两技能要求。',{'Candidates':[(1,'P',5),(2,'P',3),(2,'S',3)],'Projects':[(1,'P',3),(1,'S',3),(2,'Missing',1)]},['project_id','candidate_id','score'],[[1,2,100]],'1缺S无资格；2两技能均等要求所以100；项目2无人Missing省略。',ans(285).replace('CandidateScores.matched_skills = ProjectSkills.required_skills','CandidateScores.matched_skills <= ProjectSkills.required_skills'),'不要求全技能，错误选1的110分。'),
 ('加减分和ID并列','一个超过一个不足=105，两个候选同分取小ID。',{'Candidates':[(9,'P',5),(9,'S',1),(2,'P',4),(2,'S',2)],'Projects':[(7,'P',3),(7,'S',3)]},['project_id','candidate_id','score'],[[7,2,105]],'两人P超+10，S不足-5都105，ID2优先。',ans(285).replace('CandidateScores.score DESC, CandidateScores.candidate_id','CandidateScores.score DESC, CandidateScores.candidate_id DESC'),'错误选ID9。')])

price=ans(286)+' ORDER BY Products.product_id'
add(286,'产品ID唯一，折扣分类唯一0..100；无折扣不变，schema价格INT；结果按产品ID升序。',[
 ('折扣边界与小数计算','0保持，100免费，无记录保持，部分折扣不能整数截断。',{'Products':[(9,'Z',9),(2,'A',100),(1,'B',50),(3,'X',101)],'Discounts':[('A',0),('B',100),('X',15)]},['product_id','final_price','category'],[[1,0,'B'],[2,100,'A'],[3,85.85,'X'],[9,9,'Z']],'B50打100%最终0，A0%仍100，X101减15.15为85.85，Z没折扣9；排序1/2/3/9。',price.replace(' / 100',' DIV 100'),'整数DIV把X折扣15.15截成15，最终86而非85.85。'),
 ('部分折扣小数','101打15%应85.85且缺分类保留。',{'Products':[(1,'X',101),(2,'Y',2)],'Discounts':[('X',15)]},['product_id','final_price','category'],[[1,85.85,'X'],[2,2,'Y']],'101*(1-.15)=85.85，Y无折扣2。',price.replace('LEFT JOIN','INNER JOIN'),'漏Y无折扣产品。')],referenceIssue='题目要求product_id升序，原答案没有ORDER BY。',proposedAnswerSql=price)

add(289,'州城市组合唯一；至少3城市且至少1首字母匹配；城市名称升序串，匹配数降序州升序。',[
 ('三城市阈值和匹配','A有3城含一个A，B仅2城即使都B也不符，C3城无C不符。',{'cities':[('Alpha','Apple'),('Alpha','Beta'),('Alpha','Gamma'),('Beta','Bee'),('Beta','Bird'),('Charlie','Dog'),('Charlie','Eel'),('Charlie','Fox')]},['state','cities','matching_letter_count'],[['Alpha','Apple, Beta, Gamma',1]],'Alpha3城匹配1，Beta不足3，Charlie无匹配。',ans(289).replace('COUNT(*) >= 3','COUNT(*) >= 2'),'错误收Beta。'),
 ('并列首字母匹配数','两州各2匹配，按州升序，所有城仍串包含不匹配城。',{'cities':[('Beta','Bear'),('Beta','Bird'),('Beta','Apple'),('Alpha','Axe'),('Alpha','Ant'),('Alpha','Zebra')]},['state','cities','matching_letter_count'],[['Alpha','Ant, Axe, Zebra',2],['Beta','Apple, Bear, Bird',2]],'各3城市2匹配，Alpha先Beta；城市均升序。',ans(289).replace('matching_letter_count DESC, state','matching_letter_count DESC, state DESC'),'并列州排序反向。')])

add(291,'书ID唯一，rating可NULL；只NULL未评分，零分也是已评分；输出按ID升序。',[
 ('NULL与零分区分','0不是未评分。',{'books':[(3,'zero','a',2000,0),(2,'null','b',2001,None),(1,'rated','c',2002,4.5)]},['book_id','title','author','published_year'],[[2,'null','b',2001]],'只有书2rating NULL，3是0分已有评分。',ans(291).replace('rating IS NULL','rating IS NULL OR rating=0'),'错误包括零分书3。'),
 ('全部NULL排序','多条NULL按非连续ID升序。',{'books':[(20,'b','a',2000,None),(2,'a','a',2000,None)]},['book_id','title','author','published_year'],[[2,'a','a',2000],[20,'b','a',2000]],'两书都未评分，ID2在20前。',ans(291).replace('ORDER BY 1','ORDER BY 1 DESC'),'结果反向。')])

def title_sql(hyphen):
    boundary="IN (' ', '-')" if hyphen else "= ' '"
    return "WITH RECURSIVE chars AS (SELECT content_id,content_text,1 pos,CAST('' AS CHAR(255)) converted FROM user_content UNION ALL SELECT content_id,content_text,pos+1,CONCAT(converted,CASE WHEN pos=1 OR SUBSTRING(content_text,pos-1,1) "+boundary+" THEN UPPER(SUBSTRING(content_text,pos,1)) ELSE LOWER(SUBSTRING(content_text,pos,1)) END) FROM chars WHERE pos<=CHAR_LENGTH(content_text)) SELECT content_id,content_text original_text,converted converted_text FROM chars WHERE pos=CHAR_LENGTH(content_text)+1"
title=title_sql(False)
add(292,'无特殊字符，ID唯一；每词首大写其余小写且所有前导/中间/尾部空格原样保留。',[
 ('单字和大小写','混合大小写转词首大写。',{'user_content':[(1,'a SQL b'),(2,'WORLD')]},['content_id','original_text','converted_text'],[[1,'a SQL b','A Sql B'],[2,'WORLD','World']],'a→A，SQL→Sql，b→B，WORLD→World。',title.replace('ELSE LOWER(SUBSTRING(content_text,pos,1))','ELSE UPPER(SUBSTRING(content_text,pos,1))'),'全大写而非只首字母。'),
 ('前后及重复空格','空格数量必须保持。',{'user_content':[(3,'  hELLO  WORLD  ')]},['content_id','original_text','converted_text'],[[3,'  hELLO  WORLD  ','  Hello  World  ']],'原两前导、两中间、两尾部空格均保留。',ans(292),'原按token剩余非空递归漏掉一个尾部空格。')],referenceIssue='原token递归在剩余串为空时停止，无法保留最后一个尾部空格。',proposedAnswerSql=title)

title2=title_sql(True)
add(293,'短横分段首字母大写，其他小写；保留空格及格式，ID唯一。',[
 ('多段短横连词','超过2段也不能丢中间部分。',{'user_content':[(1,'FRONT-mid-END data')]},['content_id','original_text','converted_text'],[[1,'FRONT-mid-END data','Front-Mid-End Data']],'三个短横分段分别Front/Mid/End，中间Mid完整保留。',ans(293),'原仅首和最后短横段，输出Front-End漏Mid。'),
 ('首末空格和单字短横','短词段及尾空格也原样保留。',{'user_content':[(2,' a-B  SQL ')]},['content_id','original_text','converted_text'],[[2,' a-B  SQL ',' A-B  Sql ']],'前1空格、中2、尾1，a-B→A-B，SQL→Sql。',ans(293),'原尾空格遗失且首短横词单字分段应保留。')],referenceIssue='原只取第一个/最后一个短横段，丢中间词段；token递归丢尾部空格。',proposedAnswerSql=title2)

teams=[(1,'A'),(2,'A'),(3,'B'),(4,'B')]
add(294,'球员ID唯一，传球引用存在，timestamp固定MM:SS 00..90；45:00属1，45:01属2，同队+1对队-1。',[
 ('半场边界','45:00与45:01不能同半场。',{'Teams':teams,'Passes':[(1,'45:00',2),(1,'45:01',3),(3,'90:00',4)]},['team_name','half_number','dominance'],[['A',1,1],['A',2,-1],['B',2,1]],'A45:00成功+1属1，45:01对队-1属2，B90:00成功+1属2。',ans(294).replace("BETWEEN '00:00' AND '45:00'","BETWEEN '00:00' AND '45:01'"),'把45:01计1错误。'),
 ('成功与截获相抵','两次成功一次失误优势1，不是成功次数2。',{'Teams':teams,'Passes':[(1,'00:00',2),(2,'01:00',1),(1,'02:00',3),(3,'03:00',1)]},['team_name','half_number','dominance'],[['A',1,1],['B',1,-1]],'A+1+1-1=1，B一次失误=-1。',ans(294).replace('IF(from_team = to_team, 1, -1)','IF(from_team = to_team, 1, 0)'),'失误0使A2/B0。')])

streak="""WITH team_passes AS (SELECT f.team_name, p.pass_from,p.time_stamp,IF(f.team_name=t.team_name,1,0) success FROM Passes p JOIN Teams f ON p.pass_from=f.player_id JOIN Teams t ON p.pass_to=t.player_id), grouped AS (SELECT *,SUM(1-success) OVER(PARTITION BY team_name ORDER BY time_stamp,pass_from ROWS UNBOUNDED PRECEDING) grp FROM team_passes), streaks AS (SELECT team_name,grp,SUM(success) streak FROM grouped GROUP BY team_name,grp) SELECT teams.team_name,COALESCE(MAX(s.streak),0) longest_streak FROM (SELECT DISTINCT team_name FROM Teams) teams LEFT JOIN streaks s USING(team_name) GROUP BY teams.team_name ORDER BY teams.team_name"""
add(295,'队员与传球键唯一，传球按时序；每队被截获打断成功串，无成功传球队最长0仍属于每队。',[
 ('被截获重置','两成功、失误、三成功，最长3不是总5。',{'Teams':teams,'Passes':[(1,'00:01',2),(2,'00:02',1),(1,'00:03',3),(2,'00:04',1),(1,'00:05',2),(2,'00:06',1),(3,'00:07',4)]},['team_name','longest_streak'],[['A',3],['B',1]],'A两段成功2和3取3，B一次成功1。',streak.replace('SUM(1-success) OVER','SUM(0) OVER'),'失败不重置导致A5。'),
 ('失败与无传球队都返回零','有队只一失误、另队从未传球，最长成功0需报告。',{'Teams':teams+[(5,'C')],'Passes':[(1,'00:01',2),(3,'00:02',1)]},['team_name','longest_streak'],[['A',1],['B',0],['C',0]],'A一成功1，B失误没有成功串0，C无传球也是0。',ans(295),'原HAVING>0排除B且没有出现C。')],referenceIssue='题意要求每队最长成功传球，只有失误或无传球队应0；同刻不使用会跳号的RANK，按time_stamp及唯一pass_from稳定计算，边界数据不引入同刻冲突顺序。',proposedAnswerSql=streak)

digits="SELECT product_id,name FROM Products WHERE name REGEXP '[0-9]{3}' AND name NOT REGEXP '[0-9]{4}' ORDER BY product_id"
add(297,'产品ID唯一；名字包含3位数字且没有任何4位以上连续数字；纯3位也合法。',[
 ('纯三位与前后数字块','纯123合法，混合三位块与四位块则非法。',{'Products':[(3,'ABC123X'),(1,'123'),(2,'X123Y4567Z')]},['product_id','name'],[[1,'123'],[3,'ABC123X']],'1恰好3纯数字；3含123；2虽含123但另有4567四位而排除。',ans(297),'原不匹配纯123且忽略其他四位数字块。'),
 ('前缀后缀及零','000/123在首尾合法，12不足，1234过长。',{'Products':[(5,'000Item'),(2,'Item123'),(1,'A12B'),(3,'1234')]},['product_id','name'],[[2,'Item123'],[5,'000Item']],'2尾123、5首000均3位；1只有2位，3有4位。',digits.replace("AND name NOT REGEXP '[0-9]{4}'",''),'错误包含1234。')],referenceIssue='原regex要求三位至少一边非数字，遗漏纯三数字；存在其他四位数字块未全局排除。',proposedAnswerSql=digits)

improve=ans(298)+' ORDER BY student_id, subject'
add(298,'(学生,学科,日期)唯一，分0..100；最末严格高于首次且至少2次，非最大分；学生/学科排序。',[
 ('峰值不等于末次','中间100最后5低于首次10，不进步。',{'Scores':[(1,'M',10,'2023-01-01'),(1,'M',100,'2023-02-01'),(1,'M',5,'2023-03-01'),(2,'M',0,'2023-01-01'),(2,'M',100,'2023-02-01')]},['student_id','subject','first_score','latest_score'],[[2,'M',0,100]],'1最后5<首次10排除，2从0到100进步。',improve.replace('MAX(CASE WHEN rn_desc = 1 THEN score END)','MAX(score)'),'把峰值当最后成绩误收1。'),
 ('同分及单次不符合','最近等于首次无进步；只一次也不符。',{'Scores':[(3,'M',5,'2023-01-01'),(3,'M',5,'2023-02-01'),(4,'M',10,'2023-01-01'),(5,'P',1,'2023-01-01'),(5,'P',2,'2023-02-01')]},['student_id','subject','first_score','latest_score'],[[5,'P',1,2]],'3同分不进步，4仅一次，5有2次提高。',improve.replace('latest_score > first_score','latest_score >= first_score'),'错误包括同分3。')],referenceIssue='原答案缺题目规定student_id/subject最终排序，补明确ORDER BY。',proposedAnswerSql=improve)

email="SELECT user_id,email FROM Users WHERE REGEXP_LIKE(email,'^[A-Za-z0-9_]+@[A-Za-z]+[.]com$','c') AND NOT REGEXP_LIKE(email,'[^A-Za-z0-9_@.]','c') ORDER BY user_id"
add(299,'邮箱一个@，local仅字母数字下划线且非空，domain仅字母，精确.com后缀，按ID升序。',[
 ('点号及域名数字','a@bXcom不能把X视为点；域名含数字不符。',{'Users':[(1,'a@b.com'),(2,'a@bXcom'),(3,'a@b1.com'),(4,'a@@b.com')]},['user_id','email'],[[1,'a@b.com']],'仅1合法，2缺真正点、3域名数字、4两个@。',ans(299),'原MySQL单斜杠regex会丢转义，把点当任意字符误收2。'),
 ('局部下划线与空局部和末尾换行','_和数字local允许，空local、连字符域名、末尾换行不合法。',{'Users':[(9,'_9@Abc.com'),(2,'@abc.com'),(3,'x@ab-c.com'),(4,'x@y.com.net'),(5,'a@b.com\n')]},['user_id','email'],[[9,'_9@Abc.com']],'9 local_9和字母域名合法，其他缺local/域名连字符/非com末尾/末尾换行。',email.replace('[A-Za-z0-9_]+@','[A-Za-z0-9_]*@'),'错误收空局部2。')],referenceIssue='原SQL字符串正则点仅一个反斜杠，MySQL转义后.通配符；改用[.]明确字面点并排除ICU末尾换行。',proposedAnswerSql=email)
emit(out)
