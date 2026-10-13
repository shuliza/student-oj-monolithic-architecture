"""Curated boundary datasets for inventory IDs 10087-10101."""
from design_helpers import PROBLEMS, case, problem, emit

out = []

def add(pid, review, defs, **extra):
    out.append(problem(pid, review, [case(pid, i + 2, *d) for i, d in enumerate(defs)], **extra))


add(10087, 'Nominee 名称分组；严格超过两部音乐剧，NULL 名称也可作为分组。', [
 ('恰好两部与三部', '严格 >2 只返回三部提名人，不能把两部边界纳入。',
  {'musical': [('Musical_ID','Nominee',[(1,'Edge'),(2,'Edge'),(3,'Winner'),(4,'Winner'),(5,'Winner'),(6,None), (7,None),(8,None)] )]},
  ['Nominee'], [['Winner'], [None]], 'Edge 两部排除；Winner 三部、NULL 三部均入选。',
  PROBLEMS[10087]['answer_sql'].replace('> 2','>= 2'), '把 >2 改为 >=2 会错误返回 Edge。'),
 ('重复提名记录和无关字段', '统计每行提名记录，不按 Award/Category 去重。',
  {'musical': [('Musical_ID','Nominee',[(10,'Same'),(11,'Same'),(12,'Same'),(13,'Other'),(14,'Other'),(15,'Other'),(16,'Other')])]},
  ['Nominee'], [['Other'],['Same']], 'Same 三行、Other 四行，均返回且按分组无序。',
  PROBLEMS[10087]['answer_sql'].replace('GROUP BY `Nominee`','GROUP BY Musical_ID'), '按 Musical_ID 分组后每组仅一条，HAVING 不再返回任何提名人。')])

add(10088, 'Highschooler.ID 唯一；按 grade 统计学生行，NULL 年级可分组，阈值为至少4。', [
 ('四人/五人边界', '恰好四人和五人年级都必须包含，严格大于4会漏掉四人组。',
  {'Highschooler': [('ID','grade',[(1,9),(2,9),(3,9),(4,9),(5,10),(6,10),(7,10),(8,10),(9,10)])]},
  ['grade'], [[9],[10]], '9 年级4人、10 年级5人均入选。',
  PROBLEMS[10088]['answer_sql'].replace('>= 4','> 4'), '严格大于4会漏掉恰好四人的9年级。'),
 ('NULL年级和重复姓名', '按学生记录计数，姓名重复不应合并，NULL 年级四人也达标。',
  {'Highschooler': [('ID','name,grade',[(10,'A',None),(11,'B',None),(12,'C',None),(13,'D',None),(14,'A',9),(15,'B',9),(16,'C',9)])]},
  ['grade'], [[None]], 'NULL年级4人入选；9年级3人排除。',
  PROBLEMS[10088]['answer_sql'].replace('COUNT(*)','COUNT(grade)'), 'COUNT(grade) 忽略 NULL 组，错误漏掉 NULL。')])

add(10089, '朋友关系允许多条；平均年龄只来自 Person，查询结果保留每个满足条件的关系。', [
 ('平均年龄严格大于', '年龄恰好等于平均值的朋友必须排除。',
  {'Person': [('name','age', [('A',20),('B',30),('C',35),('D',50),('E',40)])], 'PersonFriend': [('name,friend,year',[('A','C',1),('A','D',2)])]},
  ['name','friend','age'], [['A','D',50]], '平均年龄35，朋友C恰等平均排除，D的50严格高于平均。',
  PROBLEMS[10089]['answer_sql'].replace(' > ',' >= '), '>= 会把年龄35、恰等平均的朋友C也错误返回。'),
 ('NULL年龄不影响平均', 'AVG 忽略 NULL，但朋友年龄 NULL 不应满足比较。',
  {'Person': [('name','age', [('A',20),('B',None),('C',30),('D',25)])], 'PersonFriend': [('name,friend,year',[('A','C',1),('A','D',2)])]},
  ['name','friend','age'], [['A','C',30]], 'AVG(20,30,25)=25，C的30入选，D恰等平均；B为NULL不入选。',
  PROBLEMS[10089]['answer_sql'].replace('AVG(`age`)','AVG(COALESCE(`age`,0))'), '把NULL当0改变平均值，可能错误放宽/改变边界。')])

add(10090, '未报道记者通过反连接判断；news_report 中 journalist_ID 约束存在，记者姓名可重复。', [
 ('已有报道与完全未报道', '只返回没有任何 news_report 的记者。',
  {'event': [('Event_ID',[(1,)])], 'journalist': [('journalist_ID,Name',[(1,'Covered'),(2,'Uncovered'),(3,'Covered')])], 'news_report': [('journalist_ID,Event_ID,Work_Type',[(1,1,'x'),(3,1,'y')])]},
  ['Name'], [['Uncovered']], '记者2无报道，记者1/3各有一条。',
  PROBLEMS[10090]['answer_sql'].replace('NOT `journalist_ID` IN','`journalist_ID` IN'), '把 NOT IN 改为 IN 会返回已报道记者。'),
 ('重复姓名仍逐行返回', '反连接按 ID，不应因姓名重复而去重。',
  {'event': [('Event_ID',[(1,)])], 'journalist': [('journalist_ID,Name',[(10,'Same'),(11,'Same'),(12,'Other')])], 'news_report': [('journalist_ID,Event_ID,Work_Type',[(12,1,'x')])]},
  ['Name'], [['Same'],['Same']], '两个同名ID均未报道，均应返回两行。',
  PROBLEMS[10090]['answer_sql'].replace('SELECT `Name`','SELECT DISTINCT `Name`'), 'DISTINCT 错误合并两个未报道记者。')])

add(10091, 'orchestra.Record_Company 可重复和 NULL；按管弦乐团记录数取唯一冠军。', [
 ('最大公司与恰好两条', '最多记录的唱片公司应返回，不能只挑字典序。',
  {'conductor': [('Conductor_ID',[(1,),(2,),(3,),(4,),(5,)])], 'orchestra': [('Orchestra_ID,Conductor_ID,Record_Company',[(1,1,'Edge'),(2,2,'Edge'),(3,3,'Winner'),(4,4,'Winner'),(5,5,'Winner')])]},
  ['Record_Company'], [['Winner']], 'Winner三条、Edge两条，唯一冠军为Winner。',
  PROBLEMS[10091]['answer_sql'].replace('ORDER BY COUNT(*) DESC','ORDER BY COUNT(*) ASC'), '升序会错误选只有两条记录的Edge，而不是三条的Winner。') ,
 ('NULL公司分组', 'NULL 记录参与分组和计数，唯一三条冠军为 NULL。',
  {'conductor': [('Conductor_ID',[(10,),(11,),(12,),(13,)])], 'orchestra': [('Orchestra_ID,Conductor_ID,Record_Company',[(10,10,None),(11,11,None),(12,12,None),(13,13,'Solo')])]},
  ['Record_Company'], [[None]], 'NULL公司三条、Solo一条，冠军为NULL。',
  PROBLEMS[10091]['answer_sql'].replace('COUNT(*)','COUNT(Record_Company)'), 'COUNT(Record_Company) 忽略 NULL 组，选错或无结果。')])

add(10092, 'host 与 party_host 通过 Host_ID 反连接；NULL 主持人ID不参与，姓名重复仍按ID。', [
 ('未主持与已主持', '仅没有 party_host 记录的主持人返回。',
  {'party': [('Party_ID',[(1,)])], 'host': [('Host_ID,Name',[(1,'Used'),(2,'Free'),(3,'Used')])], 'party_host': [('Party_ID,Host_ID,Is_Main_in_Charge',[(1,1,'T'),(1,3,'F')])]},
  ['Name'], [['Free']], '主持人2没有关系记录。',
  PROBLEMS[10092]['answer_sql'].replace('NOT `Host_ID` IN','`Host_ID` IN'), 'IN 会返回已主持的1、3。'),
 ('同名未主持人不去重', '按主键反连接，两个同名但不同ID均应保留。',
  {'party': [('Party_ID',[(1,)])], 'host': [('Host_ID,Name',[(10,'Same'),(11,'Same'),(12,'Used')])], 'party_host': [('Party_ID,Host_ID,Is_Main_in_Charge',[(1,12,'T')])]},
  ['Name'], [['Same'],['Same']], 'ID10/11 均未主持，返回两行同名。',
  PROBLEMS[10092]['answer_sql'].replace('SELECT `Name`','SELECT DISTINCT `Name`'), 'DISTINCT 把两个同名人合并。')])

add(10093, 'party_events 按 Party_ID 计数后连接 party；至少两场，Party_name 可重复。', [
 ('一场/两场/三场', '恰好两场必须包含，单场排除。',
  {'region': [('Region_ID',[(1,)])], 'party': [('Party_ID,Party_name,Region_ID',[(1,'One',1),(2,'Two',1),(3,'Three',1)])], 'member': [('Member_ID,Party_ID',[(1,1),(2,2),(3,3)])], 'party_events': [('Event_ID,Party_ID,Member_in_charge_ID',[(1,1,1),(2,2,2),(3,2,2),(4,3,3),(5,3,3),(6,3,3)])]},
  ['party_name'], [['Three'],['Two']], 'Two两场、Three三场入选；One一场排除。',
  PROBLEMS[10093]['answer_sql'].replace('>= 2','> 2'), '严格大于2会漏掉Two。'),
 ('同名政党按名称分组风险', '题目按 Party_ID 关联后按 party_name 分组；同名不同ID的活动应合并为两场。',
  {'region': [('Region_ID',[(1,)])], 'party': [('Party_ID,Party_name,Region_ID',[(10,'Shared',1),(11,'Shared',1),(12,'Solo',1)])], 'member': [('Member_ID,Party_ID',[(10,10),(11,11),(12,12)])], 'party_events': [('Event_ID,Party_ID,Member_in_charge_ID',[(10,10,10),(11,11,11),(12,12,12)])]},
  ['party_name'], [['Shared']], 'Shared 两个ID合计两场，按Party_ID分组的错误查询会漏掉。',
  PROBLEMS[10093]['answer_sql'].replace('GROUP BY `t2`.`party_name`','GROUP BY t2.party_id,t2.party_name'), '按ID分组后每组一场，错误无结果。')])

add(10094, 'performance.Location 按记录数聚合，地点可 NULL/空串；member_attendance 与本题无关。', [
 ('一场/两场边界', '至少两场包含恰好两场地点。',
  {'member': [('Member_ID',[(1,)])], 'performance': [('Performance_ID,Location',[(1,'One'),(2,'Pair'),(3,'Pair'),(4,'Three'),(5,'Three'),(6,'Three')])], 'member_attendance': [('Member_ID,Performance_ID,Num_of_Pieces',[(1,1,1)])]},
  ['LOCATION'], [['Pair'],['Three']], 'Pair两场、Three三场入选。',
  PROBLEMS[10094]['answer_sql'].replace('>= 2','> 2'), '严格大于2会漏Pair。'),
 ('NULL地点计数', 'COUNT(*) 应保留 NULL 地点组，空串与 NULL 分开。',
  {'member': [('Member_ID',[(1,)])], 'performance': [('Performance_ID,Location',[(10,None),(11,None),(12,''),(13,'')])], 'member_attendance': []},
  ['LOCATION'], [[None],['']], 'NULL和空串各两场均返回。',
  PROBLEMS[10094]['answer_sql'].replace('COUNT(*)','COUNT(LOCATION)'), 'COUNT(LOCATION) 忽略 NULL 地点组。')])

add(10095, 'perpetrator.Country 按行计数，NULL 国家也可分组，阈值至少两名。', [
 ('一名与两名边界', '恰好两名国家应返回，一名国家排除。',
  {'people': [('People_ID',[(1,),(2,),(3,)])], 'perpetrator': [('Perpetrator_ID,People_ID,Country',[(1,1,'One'),(2,2,'Two'),(3,3,'Two')])]},
  ['Country','COUNT(*)'], [['Two',2]], 'Two两行、One一行。',
  PROBLEMS[10095]['answer_sql'].replace('>= 2','> 2'), '严格大于2会漏掉两名国家。'),
 ('NULL国家与重复人员', 'NULL 国家两行应计数；Perpetrator_ID 不同代表两次作案记录。',
  {'people': [('People_ID',[(10,),(11,),(12,)])], 'perpetrator': [('Perpetrator_ID,People_ID,Country',[(10,10,None),(11,11,None),(12,12,'Solo')])]},
  ['Country','COUNT(*)'], [[None,2]], 'NULL国家两条达标，Solo一条排除。',
  PROBLEMS[10095]['answer_sql'].replace('COUNT(*)','COUNT(Country)'), 'COUNT(Country) 忽略 NULL 组。')])

add(10096, 'Has_Pet 关系可重复；狗与猫按学生ID集合判断，姓名可重复，结果无序。', [
 ('养狗不养猫', '狗主人中有猫者必须排除。',
  {'Student': [('StuID,Fname,Age',[(1,'DogOnly',18),(2,'Both',19),(3,'CatOnly',20)])], 'Pets': [('PetID,PetType',[(1,'dog'),(2,'cat'),(3,'dog')])], 'Has_Pet': [('StuID,PetID',[(1,1),(2,1),(2,2),(3,2)])]},
  ['fname','age'], [['DogOnly',18]], '学生1只有狗；学生2狗猫并有猫被排除。',
  PROBLEMS[10096]['answer_sql'].replace("= 'cat'", "<> 'cat'"), '错误子查询将非猫视为猫，排除错误学生。'),
 ('重复狗关系和同名学生', '查询按合法狗关系输出，同一学生两条关系返回两行；不同ID同名学生也分别输出。',
  {'Student': [('StuID,Fname,Age',[(10,'Same',18),(11,'Same',19)])], 'Pets': [('PetID,PetType',[(10,'dog'),(11,'dog')])], 'Has_Pet': [('StuID,PetID',[(10,10),(10,11),(11,11)])]},
  ['fname','age'], [['Same',18],['Same',18],['Same',19]], '学生10两条狗产生两行，学生11也输出；答案不应擅自去重关系。',
  PROBLEMS[10096]['answer_sql'].replace('SELECT `t1`.`fname`','SELECT DISTINCT `t1`.`fname`'), 'DISTINCT会错误合并学生10的两条狗关系输出，学生11不同年龄仍保留。')])

add(10097, 'phone.Hardware_Model_name 唯一；按 Accreditation_level 行数计数，NULL 级别也可分组。', [
 ('三台与四台边界', '恰好四台认证级别不满足严格 >3 的错误改写。',
  {'chip_model': [('Model_name',[(str(i),) for i in range(1,8)])], 'screen_mode': [('Graphics_mode',[(float(i),) for i in range(1,8)])], 'phone': [('Company_name,Hardware_Model_name,Accreditation_level,chip_model,screen_mode',[("C",str(i),"Edge" if i<5 else "Three",str(i),float(i)) for i in range(1,8)])]},
  ['Accreditation_level'], [['Edge']], 'Edge四台达标，Three三台严格排除。',
  PROBLEMS[10097]['answer_sql'].replace('> 3','>= 3'), '>=3 会错误纳入Three级别的三台边界组。'),
 ('NULL级别计数', 'COUNT(*) 保留 NULL 认证级别；一台 Other 不达标。',
  {'chip_model': [('Model_name',[(str(i),) for i in range(10,15)])], 'screen_mode': [('Graphics_mode',[(float(i),) for i in range(10,15)])], 'phone': [('Company_name,Hardware_Model_name,Accreditation_level,chip_model,screen_mode',[("C",str(i),None if i<14 else "Other",str(i),float(i)) for i in range(10,15)])]},
  ['Accreditation_level'], [[None]], 'NULL级别4台达标；Other1台排除。',
  PROBLEMS[10097]['answer_sql'].replace('COUNT(*)','COUNT(Accreditation_level)'), 'COUNT(Accreditation_level) 忽略NULL组。')])

add(10098, 'phone_market 关系一行一个市场/手机；按 market.Ranking 升序，库存列不影响。', [
 ('排名顺序不是ID顺序', '输出必须按 Ranking 升序，市场ID顺序故意打乱。',
  {'phone': [('Name,Phone_ID', [('P1',1),('P2',2),('P3',3)])], 'market': [('Market_ID,District,Ranking',[(1,'Late',9),(2,'First',1),(3,'Middle',5)])], 'phone_market': [('Market_ID,Phone_ID,Num_of_stock',[(1,1,1),(2,2,1),(3,3,1)])]},
  ['Name','District'], [['P2','First'],['P3','Middle'],['P1','Late']], 'Ranking 1/5/9决定输出顺序。',
  PROBLEMS[10098]['answer_sql'].replace('ORDER BY `t2`.`Ranking`','ORDER BY `t2`.`Market_ID`'), '按市场ID输出P1/P2/P3，顺序错误。'),
 ('重复库存行受PK限制，NULL名称合法', '每个关系一行；名称 NULL 也原样返回。',
  {'phone': [('Name,Phone_ID',[(None,10),('Named',11)])], 'market': [('Market_ID,District,Ranking',[(10,'A',2),(11,'B',1)])], 'phone_market': [('Market_ID,Phone_ID,Num_of_stock',[(10,10,0),(11,11,99)])]},
  ['Name','District'], [['Named','B'],[None,'A']], '按Ranking先B后A，NULL手机名不被过滤。',
  PROBLEMS[10098]['answer_sql'].replace('ORDER BY `t2`.`Ranking`','WHERE `t3`.`Name` IS NOT NULL ORDER BY `t2`.`Ranking`'), '错误过滤掉Name为NULL的合法关系。')])

add(10099, 'pilot_record 复合主键唯一；按 pilot.Rank 升序，Fleet_Series 可重复/NULL。', [
 ('军衔排序', '排序字段为 Rank 而非 Pilot_ID 或记录日期。',
  {'aircraft': [('Aircraft_ID,Fleet_Series',[(1,'F1'),(2,'F2'),(3,'F3')])], 'pilot': [('Pilot_ID,Pilot_name,Rank',[(1,'A',30),(2,'B',10),(3,'C',20)])], 'pilot_record': [('Record_ID,Pilot_ID,Aircraft_ID,Date',[(1,1,1,'2020-01-01'),(2,2,2,'2020-01-01'),(3,3,3,'2020-01-01')])]},
  ['Pilot_name','Fleet_Series'], [['B','F2'],['C','F3'],['A','F1']], 'Rank10/20/30对应B/C/A。',
  PROBLEMS[10099]['answer_sql'].replace('ORDER BY `t3`.`Rank`','ORDER BY `t3`.`Pilot_ID`'), '按Pilot_ID输出A/B/C，顺序错误。'),
 ('同名飞行员保留全部记录', '同名不同ID的记录应分别输出；唯一军衔5/6保证排序确定。',
  {'aircraft': [('Aircraft_ID,Fleet_Series',[(10,'S1'),(11,'S2')])], 'pilot': [('Pilot_ID,Pilot_name,Rank',[(10,'Same',5),(11,'Same',6)])], 'pilot_record': [('Record_ID,Pilot_ID,Aircraft_ID,Date',[(10,10,10,'2020-01-01'),(11,11,11,'2020-01-02')])]},
  ['Pilot_name','Fleet_Series'], [['Same','S1'],['Same','S2']], '军衔5的ID10先输出S1，军衔6的ID11后输出S2；按姓名合并会丢行。',
  "SELECT `t3`.`Pilot_name`, MIN(`t2`.`Fleet_Series`) FROM `pilot_record` AS `t1` JOIN `aircraft` AS `t2` ON `t1`.`Aircraft_ID`=`t2`.`Aircraft_ID` JOIN `pilot` AS `t3` ON `t1`.`Pilot_ID`=`t3`.`Pilot_ID` GROUP BY `t3`.`Pilot_name`", '按姓名聚合错误合并两个同名飞行员。')])

add(10100, 'people.Nationality 按人数记录计数；至少两人，NULL 国籍可分组。', [
 ('一人/两人边界', '恰好两人国籍必须返回。',
  {'people': [('People_ID,Nationality',[(1,'One'),(2,'Two'),(3,'Two')])], 'poker_player': []},
  ['Nationality'], [['Two']], 'Two两人，One一人。',
  PROBLEMS[10100]['answer_sql'].replace('>= 2','> 2'), '严格大于2会漏掉Two。'),
 ('NULL国籍和非玩家人员', '统计 people 全表而非只统计 poker_player，NULL 两人也返回。',
  {'people': [('People_ID,Nationality',[(10,None),(11,None),(12,'Solo')])], 'poker_player': []},
  ['Nationality'], [[None]], 'NULL国籍两人达标，Solo一人排除。',
  PROBLEMS[10100]['answer_sql'].replace('COUNT(*)','COUNT(Nationality)'), 'COUNT(Nationality) 忽略NULL分组。')])

add(10101, 'Attribute_Definitions.attribute_data_type 按定义记录计数；严格超过3，NULL 类型可分组。', [
 ('三/四条边界', '恰好四条 Bool 定义满足 >3。',
  {'Attribute_Definitions': [('attribute_id,attribute_name,attribute_data_type',[(1,'a','Bool'),(2,'b','Bool'),(3,'c','Bool'),(4,'d','Bool'),(5,'e','Text'),(6,'f','Text'),(7,'g','Text')])]},
  ['attribute_data_type'], [['Bool']], 'Bool四条，Text三条，严格 >3 只返回Bool。',
  PROBLEMS[10101]['answer_sql'].replace('> 3','>= 3'), '>=3 会错误纳入恰好三条Text定义的类型。'),
 ('NULL类型计数与重复定义', 'COUNT(*) 统计 NULL 类型定义，NULL四条应返回。',
  {'Attribute_Definitions': [('attribute_id,attribute_name,attribute_data_type',[(10,'a',None),(11,'b',None),(12,'c',None),(13,'d',None),(14,'e','Text')])]},
  ['attribute_data_type'], [[None]], 'NULL类型四条达标，Text一条排除。',
  PROBLEMS[10101]['answer_sql'].replace('COUNT(*)','COUNT(attribute_data_type)'), 'COUNT(column) 忽略NULL类型。')])

if __name__ == '__main__':
    emit(out)
