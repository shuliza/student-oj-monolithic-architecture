"""Boundary fixtures for inventory IDs 10132-10146."""
from design_helpers import PROBLEMS, literal, emit
import re

def c(pid, ordinal, label, rationale, tables, columns, rows, derivation, wrong):
    schema = re.findall(r'CREATE\s+TABLE[^;]+;', PROBLEMS[pid]['init_sql'], re.I)
    ins=[]
    for t,(fields,rs) in tables.items():
        if rs:
            ins.append('INSERT INTO `'+t+'` ('+','.join('`'+f.strip()+'`' for f in fields.split(','))+') VALUES '+','.join('('+','.join(literal(v) for v in r)+')' for r in rs)+';')
    return dict(ordinal=ordinal,label=label,rationale=rationale,initSql='\n'.join(['SET FOREIGN_KEY_CHECKS=0;']+schema+['SET FOREIGN_KEY_CHECKS=1;']+ins),expectedColumns=columns,expectedRows=rows,expectedDerivation=derivation,wrongSql=wrong,whyWrong=rationale)
def add(pid,review,cases): out.append(dict(problemId=pid,title=PROBLEMS[pid]['title'],constraintsReview=review,cases=cases))
out=[]

add(10132,'按 Staff 姓名定位最早报告日期；返回严格早于该日期的问题ID。',[
 c(10132,2,'日期边界','同日不应纳入，早一天才返回。',{'Staff':('staff_id,staff_first_name,staff_last_name',[(1,'Lysanne','Turcotte'),(2,'Other','User')]),'Product':('product_id',[(1,),(2,)]),'Problems':('problem_id,product_id,closure_authorised_by_staff_id,reported_by_staff_id,date_problem_reported',[(1,1,1,1,'2020-01-10'),(2,1,1,2,'2020-01-09'),(3,2,1,2,'2020-01-10')])},['problem_id'],[[2]],'Lysanne Turcotte最早日期为2020-01-10，严格早于它仅ID2。',PROBLEMS[10132]['answer_sql'].replace(' < ',' <= ')),
 c(10132,3,'多个目标记录取MIN','目标员工有两条报告，基准是最早一条。',{'Staff':('staff_id,staff_first_name,staff_last_name',[(1,'Lysanne','Turcotte'),(2,'Other','U')]),'Product':('product_id',[(1,)]),'Problems':('problem_id,product_id,closure_authorised_by_staff_id,reported_by_staff_id,date_problem_reported',[(1,1,1,1,'2020-02-01'),(2,1,1,1,'2020-02-10'),(3,1,1,2,'2020-02-05'),(4,1,1,2,'2020-01-31')])},['problem_id'],[[4]],'目标最早2月1日，只有ID4的1月31日早于它；MAX错误纳入ID1/3。',PROBLEMS[10132]['answer_sql'].replace('MIN(`date_problem_reported`)','MAX(`date_problem_reported`)'))])

add(10133,'按站点名称统计 train_station 关系次数，唯一最多站点。',[
 c(10133,2,'一二三列车','恰好两条不应被漏掉但冠军为三条。',{'station':('Station_ID,Name',[(1,'A'),(2,'B')]),'train':('Train_ID',[(1,),(2,),(3,),(4,),(5,)]),'train_station':('Train_ID,Station_ID',[(1,1),(2,1),(3,1),(4,2),(5,2)])},['name'],[['A']],'A三列、B两列，A唯一最多。',PROBLEMS[10133]['answer_sql'].replace('DESC','ASC')),
 c(10133,3,'同名站点合并','按名称分组，两个同名站点合计胜出。',{'station':('Station_ID,Name',[(10,'Same'),(11,'Same'),(12,'Solo')]),'train':('Train_ID',[(10,),(11,),(12,),(13,),(14,),(15,),(16,)]),'train_station':('Train_ID,Station_ID',[(10,10),(11,11),(12,12),(13,10),(14,11),(15,12),(16,12)])},['name'],[['Same']],'Same两站各2列合计4，Solo3列；按站点ID分组错误选Solo。',PROBLEMS[10133]['answer_sql'].replace('GROUP BY `t2`.`name`','GROUP BY t1.station_id,t2.name'))])

add(10134,'NOT IN 排除 Directed_by=Ben Jones 的频道，保留无动画频道。',[
 c(10134,2,'指定导演与未播放','同一套餐不同频道只要未播放仍返回。',{'TV_Channel':('id,Package_Option',[(1,'P1'),(2,'P2'),(3,'P3')]),'Cartoon':('id,Directed_by,Channel',[(1,'Ben Jones',1),(2,'Other',2)])},['package_option'],[['P2'],['P3']],'频道1被Ben Jones播放排除，2和3返回。',PROBLEMS[10134]['answer_sql'].replace('NOT `id` IN','`id` IN')),
 c(10134,3,'重复套餐保留行','两个未播放频道共享套餐，查询不去重。',{'TV_Channel':('id,Package_Option',[(10,'Same'),(11,'Same'),(12,'Used')]),'Cartoon':('id,Directed_by,Channel',[(10,'Ben Jones',12)])},['package_option'],[['Same'],['Same']],'ID10/11均未被指定导演播放，返回两行Same。',PROBLEMS[10134]['answer_sql'].replace('SELECT `package_option`','SELECT DISTINCT `package_option`'))])

add(10135,'仅有推文的用户进入平均值，AVG 忽略 NULL followers。',[
 c(10135,2,'推文集合平均','无推文用户不进分母。',{'user_profiles':('uid,followers',[(1,10),(2,20),(3,100)]),'tweets':('id,uid,text',[(1,1,'a'),(2,1,'b'),(3,2,'c')])},['AVG(`followers`)'],[[15]],'有推文用户1/2，共2名而非3条推文，(10+20)/2=15。',PROBLEMS[10135]['answer_sql'].replace(' IN ',' NOT IN ')),
 c(10135,3,'NULL follower','NULL被AVG忽略，不能当作0影响均值。',{'user_profiles':('uid,followers',[(1,10),(2,None)]),'tweets':('id,uid,text',[(1,1,'a'),(2,2,'b')])},['AVG(`followers`)'],[[10]],'两位有推文，NULL follower被AVG忽略，结果10。',PROBLEMS[10135]['answer_sql'].replace('AVG(`followers`)','AVG(COALESCE(`followers`,0))'))])

add(10136,'低于全体大学平均 Enrollment 的球队；严格小于。',[
 c(10136,2,'平均边界','等于平均不返回，低于者返回。',{'university':('School_ID,Enrollment',[(1,100),(2,200),(3,300)]),'basketball_match':('Team_ID,School_ID,Team_Name',[(1,1,'Low'),(2,2,'Equal'),(3,3,'High')])},['team_name'],[['Low']],'平均200，只有Low低于平均。',PROBLEMS[10136]['answer_sql'].replace(' < ',' <= ')),
 c(10136,3,'NULL招生','AVG忽略NULL；NULL球队比较结果为UNKNOWN不返回。',{'university':('School_ID,Enrollment',[(10,120),(11,None),(12,200)]),'basketball_match':('Team_ID,School_ID,Team_Name',[(10,10,'Low'),(11,11,'Unknown'),(12,12,'High')])},['team_name'],[['Low']],'平均(120+200)/2=160，Low返回；错误将NULL作0使平均106.67，Low被漏掉。',PROBLEMS[10136]['answer_sql'].replace('AVG(`enrollment`)','AVG(COALESCE(`enrollment`,0))'))])

add(10137,'按 contestant_number 统计票数，至少两票；同名参赛者按号码独立。',[
 c(10137,2,'一票两票边界','恰好两票入选。',{'CONTESTANTS':('contestant_number,contestant_name',[(1,'One'),(2,'Two')]),'VOTES':('vote_id,phone_number,state,contestant_number',[(1,'111','s',1),(2,'222','s',2),(3,'333','s',2)])},['contestant_number','contestant_name'],[[2,'Two']],'Two两票，One一票。',PROBLEMS[10137]['answer_sql'].replace('>= 2','> 2')),
 c(10137,3,'同名号码不合并','按号码分组，两个同名号码均可返回。',{'CONTESTANTS':('contestant_number,contestant_name',[(10,'Same'),(11,'Same')]),'VOTES':('vote_id,phone_number,state,contestant_number',[(1,'111','s',10),(2,'222','s',10),(3,'333','s',11),(4,'444','s',11)])},['contestant_number','contestant_name'],[[10,'Same'],[11,'Same']],'每个号码两票，姓名相同仍两行。',PROBLEMS[10137]['answer_sql'].replace('GROUP BY `t1`.`contestant_number`, `t1`.`contestant_name`','GROUP BY t1.contestant_name'))])

add(10138,'按 Major 统计学生人数，严格少于3；NULL专业可分组。',[
 c(10138,2,'二人与三人边界','2人入选，3人排除。',{'Student':('StuID,Major',[(1,1),(2,1),(3,2),(4,2),(5,2)])},['Major'],[[1]],'专业1两人，专业2三人。',PROBLEMS[10138]['answer_sql'].replace('< 3','<= 3')),
 c(10138,3,'NULL专业','NULL专业三人不满足少于3；COUNT(Major)错误将此组计0。',{'Student':('StuID,Major',[(10,None),(11,None),(12,None),(13,3),(14,3)])},['Major'],[[3]],'NULL三人排除，专业3两人入选。',PROBLEMS[10138]['answer_sql'].replace('COUNT(*)','COUNT(`Major`)'))])

add(10139,'排除 Sonoma 县 appellation 后，对剩余 wine 价格求 AVG。',[
 c(10139,2,'Sonoma排除及NULL价格','非Sonoma两价平均，NULL价格由AVG忽略。',{'appellations':('No,Appelation,County',[(1,'S','Sonoma'),(2,'N','Napa'),(3,'O','Other')]),'wine':('No,Appelation,Price',[(1,'S',10),(2,'N',20),(3,'O',30),(4,'O',None)])},['AVG(`price`)'],[[25]],'排除Sonoma后价格20/30，NULL忽略，平均25。',PROBLEMS[10139]['answer_sql'].replace('NOT `Appelation` IN','`Appelation` IN')),
 c(10139,3,'NULL县名产区','NULL County 不等于 Sonoma，合法关联酒应计入平均。',{'appellations':('No,Appelation,County',[(1,'S','Sonoma'),(2,'U',None)]),'wine':('No,Appelation,Price',[(1,'S',10),(2,'U',30)])},['AVG(`price`)'],[[30]],'S为Sonoma排除，U县名NULL不被子查询命中，唯一非Sonoma价格30。',"SELECT AVG(price) FROM wine")])

add(10140,'按 Author 统计不同 workshop 数，严格超过1。',[
 c(10140,2,'同一工作坊多投稿','复合PK禁止重复关系；作者同工作坊两投稿仍算一个工作坊。',{'workshop':('Workshop_ID',[(1,),(2,),(3,)]),'submission':('Submission_ID,Author',[(1,'A'),(2,'B'),(3,'B')]),'Acceptance':('Submission_ID,Workshop_ID',[(1,1),(1,2),(2,1),(3,1)])},['Author'],[['A']],'A参与工作坊1/2，B两投稿均在工作坊1，B只有一个不同工作坊。',PROBLEMS[10140]['answer_sql'].replace('COUNT(DISTINCT `t1`.`workshop_id`)','COUNT(`t1`.`workshop_id`)')),
 c(10140,3,'作者跨投稿合并','同一作者多个投稿的工作坊集合应合并。',{'workshop':('Workshop_ID',[(10,),(11,),(12,)]),'submission':('Submission_ID,Author',[(10,'Same'),(11,'Same')]),'Acceptance':('Submission_ID,Workshop_ID',[(10,10),(11,11)])},['Author'],[['Same']],'Same作者跨两投稿参与两个工作坊。',PROBLEMS[10140]['answer_sql'].replace('GROUP BY `t2`.`Author`','GROUP BY t1.Submission_ID,t2.Author'))])

add(10141,'按国家统计 countrylanguage 行，至少三种语言；国家名输出。',[
 c(10141,2,'两/三语言边界','恰好三种语言入选。',{'country':('Code,Name',[(1,'A'),(2,'B')]),'countrylanguage':('CountryCode,Language',[(1,'x'),(1,'y'),(1,'z'),(2,'x'),(2,'y')])},['COUNT(`t2`.`Language`)','Name'],[[3,'A']],'A三种、B两种。',PROBLEMS[10141]['answer_sql'].replace('> 2','> 3')),
 c(10141,3,'同名国家合并','国家代码不同但名称相同，原题按名称聚合语言行。',{'country':('Code,Name',[('AAA','Shared'),('BBB','Shared'),('CCC','Solo')]),'countrylanguage':('CountryCode,Language',[('AAA','x'),('AAA','y'),('BBB','x'),('BBB','z'),('CCC','x'),('CCC','y'),('CCC','z')])},['COUNT(`t2`.`Language`)','Name'],[[4,'Shared'],[3,'Solo']],'Shared两国各2条合计4，Solo3条；按国家代码会漏Shared。',PROBLEMS[10141]['answer_sql'].replace('GROUP BY `t1`.`Name`','GROUP BY t1.Code,t1.Name'))])

add(10142,'Team 淘汰记录严格超过3次，NULL Team 可分组。',[
 c(10142,2,'三/四次边界','四次入选，三次排除。',{'wrestler':('Wrestler_ID',[(1,)]),'Elimination':('Elimination_ID,Wrestler_ID,Team',[(1,1,'A'),(2,1,'A'),(3,1,'A'),(4,1,'A'),(5,1,'B'),(6,1,'B'),(7,1,'B')])},['Team'],[['A']],'A四次、B三次。',PROBLEMS[10142]['answer_sql'].replace('> 3','>= 3')),
 c(10142,3,'NULL队伍','NULL队伍四条记录应入选。',{'wrestler':('Wrestler_ID',[(10,)]),'Elimination':('Elimination_ID,Wrestler_ID,Team',[(10,10,None),(11,10,None),(12,10,None),(13,10,None)])},['Team'],[[None]],'NULL Team四次达标。',PROBLEMS[10142]['answer_sql'].replace('COUNT(*)','COUNT(`Team`)'))])

add(10143,'按 activity_name 统计参与关系，唯一最多活动。',[
 c(10143,2,'参与数排序','活动参与数3胜2。',{'Activity':('actid,activity_name',[(1,'A'),(2,'B')]),'Student':('StuID',[(1,),(2,),(3,),(4,),(5,)]),'Participates_in':('stuid,actid',[(1,1),(2,1),(3,1),(4,2),(5,2)])},['activity_name'],[['A']],'A三人，B两人。',PROBLEMS[10143]['answer_sql'].replace('DESC','ASC')),
 c(10143,3,'同名活动合并','按名称分组，同名活动参与记录合计。',{'Activity':('actid,activity_name',[(10,'Same'),(11,'Same'),(12,'Solo')]),'Student':('StuID',[(10,),(11,),(12,),(13,),(14,),(15,),(16,)]),'Participates_in':('stuid,actid',[(10,10),(11,11),(12,12),(13,10),(14,11),(15,12),(16,12)])},['activity_name'],[['Same']],'Same两个活动各2人合计4，Solo3人；错误按活动ID分组会选Solo。',PROBLEMS[10143]['answer_sql'].replace('GROUP BY `t1`.`activity_name`','GROUP BY t2.actid,t1.activity_name'))])

add(10144,'按 Winning_Aircraft 统计胜场，唯一最多飞机。',[
 c(10144,2,'胜场计数','飞机1三胜、飞机2两胜。',{'pilot':('Pilot_Id,Name,Age',[(1,'P1',20),(2,'P2',21)]),'aircraft':('Aircraft_ID,Aircraft,Description,Max_Gross_Weight,Total_disk_area,Max_disk_Loading',[(1,'A','d','1','1','1'),(2,'B','d','1','1','1')]),'match':('Round,Winning_Pilot,Winning_Aircraft',[(1,1,1),(2,1,1),(3,2,1),(4,2,2),(5,1,2)])},['Aircraft'],[['A']],'A三胜，B两胜。',PROBLEMS[10144]['answer_sql'].replace('DESC','ASC')),
 c(10144,3,'同名飞机合并','不同飞机ID具有同名称，按名称合计胜场。',{'pilot':('Pilot_Id,Name,Age',[(10,'P',20)]),'aircraft':('Aircraft_ID,Aircraft,Description,Max_Gross_Weight,Total_disk_area,Max_disk_Loading',[(10,'Shared','d','1','1','1'),(11,'Shared','d','1','1','1'),(12,'Solo','d','1','1','1')]),'match':('Round,Winning_Pilot,Winning_Aircraft',[(1,10,10),(2,10,10),(3,10,11),(4,10,11),(5,10,12),(6,10,12),(7,10,12)])},['Aircraft'],[['Shared']],'Shared两个飞机各2胜合计4，Solo3胜；按飞机ID错误选Solo。',PROBLEMS[10144]['answer_sql'].replace('GROUP BY `t1`.`Aircraft`','GROUP BY t1.Aircraft_ID,t1.Aircraft'))])

add(10145,'男性且至少一条 food 类型过敏关系；按学生去重计数。',[
 c(10145,2,'男女与环境过敏','只计男性食物过敏，环境过敏排除。',{'Allergy_Type':('Allergy,AllergyType',[('Egg','food'),('Pollen','environmental')]),'Student':('StuID,Sex',[(1,'M'),(2,'M'),(3,'F')]),'Has_Allergy':('StuID,Allergy',[(1,'Egg'),(2,'Pollen'),(3,'Egg')])},['COUNT(*)'],[[1]],'仅男性学生1有食物过敏。',PROBLEMS[10145]['answer_sql'].replace("`sex` = 'M'","1=1")),
 c(10145,3,'同一学生多食物过敏','COUNT学生行而非过敏关系行，学生1两种食物仍计1。',{'Allergy_Type':('Allergy,AllergyType',[('Egg','food'),('Milk','food')]),'Student':('StuID,Sex',[(10,'M'),(11,'M')]),'Has_Allergy':('StuID,Allergy',[(10,'Egg'),(10,'Milk'),(11,'Egg')])},['COUNT(*)'],[[2]],'男性食物过敏学生为10、11共2人。',"SELECT COUNT(*) FROM Student s JOIN Has_Allergy h ON s.StuID=h.StuID JOIN Allergy_Type a ON h.Allergy=a.Allergy WHERE s.Sex=\'M\' AND a.AllergyType=\'food\'")])

add(10146,'按 apt_type_code 记录数取唯一最常见类型，NULL 类型可分组。',[
 c(10146,2,'两/三套类型','Flat三套、Studio两套，唯一冠军Flat。',{'Apartment_Buildings':('building_id',[(1,)]),'Apartments':('apt_id,building_id,apt_type_code',[(1,1,'Flat'),(2,1,'Flat'),(3,1,'Flat'),(4,1,'Studio'),(5,1,'Studio')])},['apt_type_code'],[['Flat']],'Flat三条，Studio两条。',PROBLEMS[10146]['answer_sql'].replace('DESC','ASC')),
 c(10146,3,'NULL类型','NULL类型三条应参与COUNT(*)并成为冠军。',{'Apartment_Buildings':('building_id',[(10,)]),'Apartments':('apt_id,building_id,apt_type_code',[(10,10,None),(11,10,None),(12,10,None),(13,10,'Flat')])},['apt_type_code'],[[None]],'NULL三条、Flat一条，冠军为NULL。',PROBLEMS[10146]['answer_sql'].replace('COUNT(*)','COUNT(`apt_type_code`)'))])

if __name__ == '__main__': emit(out)
