"""Hand-derived independent datasets for inventory 425:440 (10147-10161)."""
import re
from design_helpers import PROBLEMS, literal, emit

out = []
def c(pid, ordinal, label, rationale, tables, columns, rows, derivation, wrong):
    schema = re.findall(r'CREATE\s+TABLE[^;]+;', PROBLEMS[pid]['init_sql'], re.I)
    inserts = []
    for table, (fields, data) in tables.items():
        if data:
            inserts.append('INSERT INTO `' + table + '` (' + ','.join('`' + f + '`' for f in fields.split(',')) + ') VALUES ' + ','.join('(' + ','.join(literal(v) for v in row) + ')' for row in data) + ';')
    return dict(ordinal=ordinal,label=label,rationale=rationale,initSql='\n'.join(['SET FOREIGN_KEY_CHECKS=0;'] + schema + ['SET FOREIGN_KEY_CHECKS=1;'] + inserts),expectedColumns=columns,expectedRows=rows,expectedDerivation=derivation,wrongSql=wrong,whyWrong=rationale)
def add(pid,review,cases):
    out.append(dict(problemId=pid,title=PROBLEMS[pid]['title'],constraintsReview=review,cases=cases))
def ans(pid): return PROBLEMS[pid]['answer_sql']

add(10147,'architect.id 和 bridge.id 唯一；bridge 外键可NULL，但只连接有建筑师的桥；至少三座。',[
 c(10147,2,'两座与三座边界','恰好三座纳入，两座排除。',
   {'architect':('id,name',[(1,'Pair'),(2,'Three'),(3,'Zero')]),'bridge':('id,architect_id',[(1,1),(2,1),(3,2),(4,2),(5,2),(6,None)])},
   ['id','name'],[[2,'Three']],'建筑师1两桥、2三桥、3零桥；NULL外键桥不参与，只有2。',ans(10147).replace('>= 3','> 3')),
 c(10147,3,'同名建筑师独立计数','按名字分组会将两位各两座的建筑师合并为四座。',
   {'architect':('id,name',[(10,'Same'),(11,'Same'),(12,'Winner')]),'bridge':('id,architect_id',[(1,10),(2,10),(3,11),(4,11),(5,12),(6,12),(7,12)])},
   ['id','name'],[[12,'Winner']],'10/11各两座不达标，12三座达标；同名不能合并。',ans(10147).replace('GROUP BY `t1`.`id`, `t1`.`name`','GROUP BY t1.name'))])

add(10148,'Parts PK 唯一，Part_Faults.part_id NOT NULL合法外键；统计故障定义行而非名称。',[
 c(10148,2,'两次与三次故障','超过2含3，不含2。',
   {'Parts':('part_id,part_name',[(1,'Pair'),(2,'Three'),(3,'None')]),'Part_Faults':('part_fault_id,part_id',[(1,1),(2,1),(3,2),(4,2),(5,2)])},
   ['part_name','part_id'],[['Three',2]],'零件1两条、2三条、3零条，仅2。',ans(10148).replace('> 2','>= 2')),
 c(10148,3,'NULL零件名称','nullable零件名称也需按ID计入故障数，不能COUNT(name)。',
   {'Parts':('part_id,part_name',[(10,None),(11,'Other')]),'Part_Faults':('part_fault_id,part_id',[(1,10),(2,10),(3,10),(4,11)])},
   ['part_name','part_id'],[[None,10]],'10名称NULL但三条故障达标；11一条排除。',ans(10148).replace('COUNT(*)','COUNT(t1.part_name)'))])

add(10149,'ship.lost_in_battle 可NULL且合法FK；只查Brig，DISTINCT按战役ID和名称去重。',[
 c(10149,2,'多艘Brig同一战役','两个Brig关联同一战役只输出一次；其他型排除。',
   {'battle':('id,name',[(1,'B1'),(2,'Other'),(3,'Empty')]),'ship':('id,lost_in_battle,ship_type',[(1,1,'Brig'),(2,1,'Brig'),(3,2,'Frigate'),(4,None,'Brig')])},
   ['id','name'],[[1,'B1']],'B1有两艘Brig但去重一行；Other仅Frigate、无关联船不输出。',ans(10149).replace('SELECT DISTINCT','SELECT')),
 c(10149,3,'精确船型和同名战役','Brigantine不能匹配；相同战役名称不同ID仍是两行。',
   {'battle':('id,name',[(10,'Same'),(11,'Same'),(12,'Prefix')]),'ship':('id,lost_in_battle,ship_type',[(10,10,'Brig'),(11,11,'Brig'),(12,12,'Brigantine'),(13,12,None)])},
   ['id','name'],[[10,'Same'],[11,'Same']],'10/11各有Brig，12只有Brigantine/NULL船型不匹配。',ans(10149).replace("= 'Brig'","LIKE 'Brig%'"))])

add(10150,'Student_Addresses.student/address/date NOT NULL；父学生地址合法，AVG忽略NULL，唯一最高平均。',[
 c(10150,2,'平均值与总租金相反','应按AVG租金而非SUM选地址。',
   {'Addresses':('address_id,city',[(1,'Many'),(2,'High')]),'Students':('student_id,address_id',[(1,1),(2,1),(3,2)]),'Student_Addresses':('student_id,address_id,date_address_from,monthly_rental',[(1,1,'2020-01-01',100),(2,1,'2020-01-01',100),(3,2,'2020-01-01',150)])},
   ['address_id','city'],[[2,'High']],'地址1平均100总200；地址2平均150总150，最高平均地址2。',ans(10150).replace('AVG(`monthly_rental`)','SUM(`monthly_rental`)')),
 c(10150,3,'NULL租金忽略','NULL不能以零填充平均分母，城市NULL应原样输出。',
   {'Addresses':('address_id,city',[(10,None),(11,'Runner')]),'Students':('student_id,address_id',[(10,10),(11,10),(12,11)]),'Student_Addresses':('student_id,address_id,date_address_from,monthly_rental',[(10,10,'2020-01-01',200),(11,10,'2020-01-01',None),(12,11,'2020-01-01',150)])},
   ['address_id','city'],[[10,None]],'10平均200（NULL忽略）高于11的150；若NULL当0，10变100会选11。',ans(10150).replace('AVG(`monthly_rental`)','AVG(COALESCE(monthly_rental,0))'))])

add(10151,'people唯一ID；Birth_Place nullable，按行数选唯一最大出生地。',[
 c(10151,2,'计数与名称排序不同','出生地Z三人胜A一人，不由名字字典序决定。',
   {'people':('People_ID,Birth_Place',[(1,'Z'),(2,'Z'),(3,'Z'),(4,'A')])},
   ['Birth_Place'],[['Z']],'Z三人、A一人，唯一最大Z。',ans(10151).replace('ORDER BY COUNT(*) DESC','ORDER BY Birth_Place')),
 c(10151,3,'NULL出生地最大','NULL出生地三人仍计入COUNT(*)，不能COUNT(Birth_Place)。',
   {'people':('People_ID,Birth_Place',[(10,None),(11,None),(12,None),(13,'Known'),(14,'Known')])},
   ['Birth_Place'],[[None]],'NULL组3，Known组2，NULL唯一最多。',ans(10151).replace('COUNT(*)','COUNT(Birth_Place)'))])

add(10152,'publication PK唯一，Book_ID可NULL；Publisher按发布记录计数，大于1。',[
 c(10152,2,'一本书多次出版','恰好两条出版记录达标，即使引用同一本书。',
   {'book':('Book_ID',[(1,),(2,)]),'publication':('Publication_ID,Book_ID,Publisher',[(1,1,'Pair'),(2,1,'Pair'),(3,2,'Solo')])},
   ['Publisher'],[['Pair']],'Pair同书两条出版仍算2，Solo1。',ans(10152).replace('COUNT(*)','COUNT(DISTINCT Book_ID)')),
 c(10152,3,'NULL出版社分组','两个NULL出版商记录也应返回NULL组。',
   {'publication':('Publication_ID,Publisher',[(10,None),(11,None),(12,'Solo')])},
   ['Publisher'],[[None]],'NULL出版社两条，Solo一条。',ans(10152).replace('COUNT(*)','COUNT(Publisher)'))])

add(10153,'兼容关系复合PK防重复；按browser.id和name分组，未关联浏览器不参与。唯一冠军。',[
 c(10153,2,'兼容数与市场份额相反','最大兼容数浏览器不是最大市场份额。',
   {'Web_client_accelerator':('id',[(1,),(2,),(3,)]),'browser':('id,name,market_share',[(1,'Many',1),(2,'Popular',99),(3,'Unused',100)]),'accelerator_compatible_browser':('accelerator_id,browser_id',[(1,1),(2,1),(3,1),(1,2)])},
   ['id','name'],[[1,'Many']],'Many三兼容关系、Popular一条；Unused无关系，不返回。',ans(10153).replace('ORDER BY COUNT(*) DESC','ORDER BY MAX(t1.market_share) DESC')),
 c(10153,3,'NULL名称与年份','NULL浏览器名称也返回，nullable兼容年份不应用作计数。',
   {'Web_client_accelerator':('id',[(10,),(11,),(12,)]),'browser':('id,name',[(10,None),(11,'Other')]),'accelerator_compatible_browser':('accelerator_id,browser_id,compatible_since_year',[(10,10,None),(11,10,None),(12,11,2020)])},
   ['id','name'],[[10,None]],'浏览器10两条、11一条；NULL年份两条照算。',ans(10153).replace('COUNT(*)','COUNT(t2.compatible_since_year)'))])

add(10154,'people.Height nullable，AVG忽略NULL，严格小于平均；姓名重复应保留。',[
 c(10154,2,'等于平均高度排除','三人100/200/300平均200，等于平均不入选。',
   {'people':('People_ID,Name,Height',[(1,'Low',100),(2,'Equal',200),(3,'High',300),(4,'Unknown',None)])},
   ['name'],[['Low']],'非NULL均值200，只有100低于平均，NULL比较不成立。',ans(10154).replace(' < ',' <= ')),
 c(10154,3,'同名低于平均人员','两位同名不同人必须输出两行，不能DISTINCT。',
   {'people':('People_ID,Name,Height',[(10,'Same',100),(11,'Same',100),(12,'High',400)])},
   ['name'],[['Same'],['Same']],'平均200，两个100都入选，同名输出两行。',ans(10154).replace('SELECT `name`','SELECT DISTINCT `name`'))])

add(10155,'合法continent/country/maker父子FK；只限欧洲，制造商数至少3。',[
 c(10155,2,'三家边界与非欧洲','欧洲三家入选，两家排除；非欧洲四家也排除。',
   {'continents':('ContId,Continent',[(1,'europe'),(2,'asia')]),'countries':('CountryId,CountryName,Continent',[(1,'Three',1),(2,'Two',1),(3,'Asian',2)]),'car_makers':('Id,Country',[(1,1),(2,1),(3,1),(4,2),(5,2),(6,3),(7,3),(8,3),(9,3)])},
   ['CountryName'],[['Three']],'欧洲Three3达标、Two2排除，Asian虽4但非欧洲。',ans(10155).replace('>= 3','> 3')),
 c(10155,3,'同名国家合并','题目按CountryName分组；不同ID同名国家制造商需合并。',
   {'continents':('ContId,Continent',[(1,'europe')]),'countries':('CountryId,CountryName,Continent',[(10,'Shared',1),(11,'Shared',1),(12,'Only',1)]),'car_makers':('Id,Country',[(1,10),(2,10),(3,11),(4,11),(5,12),(6,12)])},
   ['CountryName'],[['Shared']],'Shared跨10/11合计4，Only2；按国家ID错误漏Shared。',ans(10155).replace('GROUP BY `t1`.`CountryName`','GROUP BY t1.CountryId,t1.CountryName'))])

add(10156,'capacity严格>300先筛选；每Location需至少两家满足容量，NULL容量排除。',[
 c(10156,2,'容量300与301','300不能计入合格影院，地点需两家>300。',
   {'cinema':('Cinema_ID,Capacity,Location',[(1,300,'Edge'),(2,301,'Edge'),(3,301,'Pair'),(4,400,'Pair'),(5,None,'Pair')])},
   ['LOCATION'],[['Pair']],'Edge仅一合格，Pair两家合格；300和NULL不计。',ans(10156).replace('> 300','>= 300')),
 c(10156,3,'NULL地点两影院','COUNT(*)应计入NULL地点合法组，单影院地点不入选。',
   {'cinema':('Cinema_ID,Capacity,Location',[(10,301,None),(11,500,None),(12,1000,'Solo')])},
   ['LOCATION'],[[None]],'NULL地点两家>300，Solo一家；NULL地点返回。',ans(10156).replace('COUNT(*)','COUNT(LOCATION)'))])

add(10157,'hosting_city.Year唯一，FK合法；按城市名称统计举办关系次数而非不同match。',[
 c(10157,2,'同赛事不同年均计数','同一个match在两年举办仍计2，不能COUNT DISTINCT match。',
   {'city':('City_ID,City',[(1,'Repeat'),(2,'Other')]),'match':('Match_ID',[(1,),(2,),(3,)]),'hosting_city':('Year,Match_ID,Host_City',[(2001,1,1),(2002,1,1),(2003,1,1),(2004,2,2),(2005,3,2)])},
   ['city'],[['Repeat']],'Repeat3年，Other2年；distinct match错误1对2，选Other。',ans(10157).replace('COUNT(*)','COUNT(DISTINCT t2.Match_ID)')),
 c(10157,3,'同名城市合计','按名称聚合，两个同名ID应合计4胜Solo3。',
   {'city':('City_ID,City',[(10,'Shared'),(11,'Shared'),(12,'Solo')]),'match':('Match_ID',[(1,)]),'hosting_city':('Year,Match_ID,Host_City',[(2001,1,10),(2002,1,10),(2003,1,11),(2004,1,11),(2005,1,12),(2006,1,12),(2007,1,12)])},
   ['city'],[['Shared']],'Shared两城各2共4，Solo3，按ID错误选Solo。',ans(10157).replace('GROUP BY `t1`.`city`','GROUP BY t1.City_ID,t1.city'))])

add(10158,'mountain.Range nullable；山峰PK唯一，COUNT山峰数取唯一最大，攀登者不相关。',[
 c(10158,2,'山峰数不是高度','最多山峰山脉胜高度更高但仅一峰山脉。',
   {'mountain':('Mountain_ID,Range,Height',[(1,'Many',100),(2,'Many',200),(3,'Many',300),(4,'Tall',9000)])},
   ['Range'],[['Many']],'Many3峰，Tall1峰，按高度错误Tall。',ans(10158).replace('COUNT(*)','MAX(Height)')),
 c(10158,3,'NULL山脉组','NULL山脉三峰高于已知山脉两峰。',
   {'mountain':('Mountain_ID,Range',[(10,None),(11,None),(12,None),(13,'Known'),(14,'Known')])},
   ['Range'],[[None]],'NULL3峰、Known2峰，NULL组最多。',ans(10158).replace('COUNT(*)','COUNT(`Range`)'))])

add(10159,'Student.Major为INTEGER；只统计600专业Member_of_club记录，关系表允许重复，唯一冠军。',[
 c(10159,2,'只限600专业','其他专业会员再多不能改变600专业冠军。',
   {'Student':('StuID,Major',[(1,600),(2,600),(3,500),(4,500),(5,500)]),'Club':('ClubID,ClubName',[(1,'Correct'),(2,'Large')]),'Member_of_club':('StuID,ClubID',[(1,1),(2,1),(1,2),(3,2),(4,2),(5,2)])},
   ['clubname'],[['Correct']],'600专业Correct2、Large1；全专业Large4会误选Large。',ans(10159).replace("WHERE `t3`.`major` = '600' ",'')),
 c(10159,3,'重复会员关系记录','无PK关系表允许重复；原答案统计关系行，不能distinct学生。',
   {'Student':('StuID,Major',[(10,600),(11,600)]),'Club':('ClubID,ClubName',[(10,'Repeated'),(11,'Other')]),'Member_of_club':('StuID,ClubID',[(10,10),(10,10),(10,10),(10,11),(11,11)])},
   ['clubname'],[['Repeated']],'Repeated三条关系、Other两条；distinct学生会变1对2错误选Other。',ans(10159).replace('COUNT(*)','COUNT(DISTINCT t2.StuID)'))])

add(10160,'member.Membership_card nullable；统计会员记录严格超过5，不要求购买或happy_hour连接。',[
 c(10160,2,'五人与六人边界','六人达标，五人不达标。',
   {'member':('Member_ID,Membership_card',[(i,'Six') for i in range(1,7)]+[(i,'Five') for i in range(7,12)])},
   ['Membership_card'],[['Six']],'Six6人、Five5人，严格>5仅Six。',ans(10160).replace('> 5','>= 5')),
 c(10160,3,'NULL会员卡','六名NULL会员卡记录也形成满足条件分组。',
   {'member':('Member_ID,Membership_card',[(i,None) for i in range(10,16)]+[(16,'Solo')])},
   ['Membership_card'],[[None]],'NULL卡六人入选；Solo1人排除。',ans(10160).replace('COUNT(*)','COUNT(Membership_card)'))])

add(10161,'DEPARTMENT按名称和地址组合分组，学生FK合法；不包含无学生院系。各组人数唯一，前三有确定顺序。',[
 c(10161,2,'四院系前三截断','人数4/3/2/1，只返回降序前三。',
   {'DEPARTMENT':('DEPT_CODE,DEPT_NAME,DEPT_ADDRESS',[(str(i),'D'+str(i),'A'+str(i)) for i in range(1,6)]),'STUDENT':('STU_NUM,DEPT_CODE',[(1,'1'),(2,'1'),(3,'1'),(4,'1'),(5,'2'),(6,'2'),(7,'2'),(8,'3'),(9,'3'),(10,'4')])},
   ['dept_name','dept_address','COUNT(*)'],[['D1','A1',4],['D2','A2',3],['D3','A3',2]],'D1=4、D2=3、D3=2、D4=1、D5=0；前三4/3/2。',ans(10161).replace('DESC','ASC')),
 c(10161,3,'同名不同地址独立','按名称和地址都分组，不能只按名称合并。',
   {'DEPARTMENT':('DEPT_CODE,DEPT_NAME,DEPT_ADDRESS',[('a','Shared','North'),('b','Shared','South'),('c','Other',None)]),'STUDENT':('STU_NUM,DEPT_CODE',[(1,'a'),(2,'a'),(3,'a'),(4,'b'),(5,'b'),(6,'c')])},
   ['dept_name','dept_address','COUNT(*)'],[['Shared','North',3],['Shared','South',2],['Other',None,1]],'North3、South2分别一行，Other1；三组全返回按人数排序。',ans(10161).replace('GROUP BY `t2`.`dept_name`, `t2`.`dept_address`','GROUP BY t2.dept_name'))])

if __name__ == '__main__': emit(out)
