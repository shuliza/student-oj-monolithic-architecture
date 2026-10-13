"""Hand-derived independent datasets for inventory 440:455 (10162-10176)."""
from build_426_440 import c
from design_helpers import PROBLEMS, emit

out=[]
def add(pid,review,cases):
    out.append(dict(problemId=pid,title=PROBLEMS[pid]['title'],constraintsReview=review,cases=cases))
def ans(pid): return PROBLEMS[pid]['answer_sql']

add(10162,'Department.DNO唯一；AS无建筑限制，EN必须NEB；UNION按DName去重。',[
 c(10162,2,'AS任意建筑与EN限定建筑','AS部门即使不在NEB也应返回，EN非NEB排除。',
   {'Department':('DNO,DName,Division,Building',[(1,'AS-other','AS','Other'),(2,'EN-NEB','EN','NEB'),(3,'EN-other','EN','Other'),(4,'Wrong','XX','NEB'),(5,'AS-null','AS',None)])},
   ['DName'],[['AS-other'],['EN-NEB'],['AS-null']],'AS两个部门不受建筑约束，EN只入NEB，共三名称。',ans(10162).replace("WHERE `Division` = 'AS'","WHERE `Division` = 'AS' AND Building='NEB'")),
 c(10162,3,'UNION按姓名去重','两个符合分支的不同部门同名只能返回一行。',
   {'Department':('DNO,DName,Division,Building',[(10,'Same','AS','Other'),(11,'Same','EN','NEB'),(12,'Only','EN','Other')])},
   ['DName'],[['Same']],'Same同时来自AS和EN-NEB，两分支UNION合成一行；Only不匹配。',ans(10162).replace(' UNION ',' UNION ALL '))])

add(10163,'dept_locations复合PK禁止同部门同地点重复，Houston精确匹配；部门名称未唯一，原查询保留重复。',[
 c(10163,2,'精确地点筛选','Houston匹配、Houston East和NULL不匹配。',
   {'department':('Dnumber,Dname',[(1,'Correct'),(2,'Prefix'),(3,'Unknown')]),'dept_locations':('Dnumber,Dlocation',[(1,'Houston'),(1,'Dallas'),(2,'Houston East'),(3,'Other')])},
   ['dname'],[['Correct']],'1有Houston，一次返回；2只有前缀地点不能返回。',ans(10163).replace("= 'Houston'","LIKE 'Houston%'")),
 c(10163,3,'同名不同部门保留','两个同名部门位于Houston应分别输出。',
   {'department':('Dnumber,Dname',[(10,'Same'),(11,'Same'),(12,'Unused')]),'dept_locations':('Dnumber,Dlocation',[(10,'Houston'),(11,'Houston'),(12,'Dallas')])},
   ['dname'],[['Same'],['Same']],'10/11同名均有Houston位置，输出两行Same。',ans(10163).replace('SELECT `t1`.`dname`','SELECT DISTINCT `t1`.`dname`'))])

add(10164,'company.Headquarters可NULL，统计公司记录数>=2。',[
 c(10164,2,'一二三公司边界','恰好两家公司总部必须返回。',
   {'company':('Company_ID,Headquarters',[(1,'Solo'),(2,'Pair'),(3,'Pair'),(4,'Triple'),(5,'Triple'),(6,'Triple')])},
   ['Headquarters'],[['Pair'],['Triple']],'Solo1排除、Pair2和Triple3入选。',ans(10164).replace('>= 2','> 2')),
 c(10164,3,'NULL和空串总部分组','NULL与空串各两公司，均独立返回。',
   {'company':('Company_ID,Headquarters',[(10,None),(11,None),(12,''),(13,''),(14,'Solo')])},
   ['Headquarters'],[[None],['']],'NULL2、空串2分别达标，Solo1排除。',ans(10164).replace('COUNT(*)','COUNT(Headquarters)'))])

add(10165,'Companies行业按记录数降序，行业可NULL；各组数量均不同，排序确定。',[
 c(10165,2,'数量顺序与字典序不同','Z3、M2、A1，需按公司数而非行业名称排序。',
   {'Companies':('id,Industry',[(1,'Z'),(2,'Z'),(3,'Z'),(4,'M'),(5,'M'),(6,'A')])},
   ['Industry'],[['Z'],['M'],['A']],'分组Z=3、M=2、A=1，降序Z/M/A。',ans(10165).replace('ORDER BY COUNT(*) DESC','ORDER BY Industry')),
 c(10165,3,'NULL行业参与排序','NULL3条必须排在Known2、Solo1之前。',
   {'Companies':('id,Industry',[(10,None),(11,None),(12,None),(13,'Known'),(14,'Known'),(15,'Solo')])},
   ['Industry'],[[None],['Known'],['Solo']],'NULL3、Known2、Solo1，按COUNT(*)递减。',ans(10165).replace('COUNT(*)','COUNT(Industry)'))])

add(10166,'concert.Year为TEXT按数值与2013比较，规范年份字符串；先筛>2013再按(name,capacity)分组，唯一冠军。',[
 c(10166,2,'2013边界不算','边界年份不能加入冠军场次。',
   {'stadium':('Stadium_ID,Name,Capacity',[(1,'Edge',100),(2,'New',200)]),'concert':('concert_ID,Stadium_ID,Year',[(1,1,'2013'),(2,1,'2013'),(3,1,'2014'),(4,2,'2014'),(5,2,'2020'),(6,1,None)])},
   ['name','capacity'],[['New',200]],'Edge严格>2013仅1场，New2场；>=2013错算Edge3场。',ans(10166).replace('> 2013','>= 2013')),
 c(10166,3,'同名不同容量','不同容量体育场不能因同名合并；按组合计数。',
   {'stadium':('Stadium_ID,Name,Capacity',[(10,'Shared',100),(11,'Shared',200),(12,'Winner',300)]),'concert':('concert_ID,Stadium_ID,Year',[(1,10,'2014'),(2,10,'2015'),(3,11,'2014'),(4,11,'2015'),(5,12,'2014'),(6,12,'2015'),(7,12,'2016')])},
   ['name','capacity'],[['Winner',300]],'Shared100=2、Shared200=2，Winner300=3，唯一冠军Winner；仅名称会合计Shared4。',ans(10166).replace('GROUP BY `t2`.`name`, `t2`.`capacity`','GROUP BY t2.name'))])

add(10167,'city.County_ID合法可NULL外键；Crime_rate严格<100，NULL不满足，输出城市每行。',[
 c(10167,2,'犯罪率99/100/NULL','100边界不能选入，NULL比较也不成立。',
   {'county_public_safety':('County_ID,Crime_rate',[(1,99),(2,100),(3,None)]),'city':('City_ID,County_ID,Name',[(1,1,'Low'),(2,2,'Equal'),(3,3,'Unknown'),(4,None,'NoCounty')])},
   ['name'],[['Low']],'只有县1的99<100，城市Low返回；边界、NULL、无县均不返回。',ans(10167).replace('< 100','<= 100')),
 c(10167,3,'同名城市逐行保留','同名不同城市ID在低犯罪率县都需输出。',
   {'county_public_safety':('County_ID,Crime_rate',[(10,1),(11,2)]),'city':('City_ID,County_ID,Name',[(10,10,'Same'),(11,11,'Same'),(12,11,None)])},
   ['name'],[['Same'],['Same'],[None]],'三个城市均属于<100的县；同名两行与NULL名称都保留。',ans(10167).replace('SELECT `name`','SELECT DISTINCT `name`'))])

add(10168,'course_arrange复合PK的teacher_id非NULL，FK合法；未授课通过教师ID反连接，姓名可重复。',[
 c(10168,2,'有无授课','任一授课安排即排除，与安排Grade无关。',
   {'course':('Course_ID',[(1,)]),'teacher':('Teacher_ID,Name',[(1,'Used'),(2,'Free'),(3,'UsedAgain')]),'course_arrange':('Course_ID,Teacher_ID,Grade',[(1,1,1),(1,3,2)])},
   ['Name'],[['Free']],'1/3各有安排，只有2从未授课。',ans(10168).replace('NOT `Teacher_id` IN','`Teacher_id` IN')),
 c(10168,3,'未授课同名教师','同名不同教师各无安排，结果须保留两行。',
   {'course':('Course_ID',[(10,)]),'teacher':('Teacher_ID,Name',[(10,'Same'),(11,'Same'),(12,'Used')]),'course_arrange':('Course_ID,Teacher_ID,Grade',[(10,12,1)])},
   ['Name'],[['Same'],['Same']],'10/11均无安排，即使同名仍两行。',ans(10168).replace('SELECT `Name`','SELECT DISTINCT `Name`'))])

doc_parents={'Ref_Document_Types':('document_type_code,document_type_description',[('t','Type')]),'Ref_Document_Status':('document_status_code,document_status_description',[('s','Status')])}
add(10169,'Draft_Copies复合PK(document,draft,copy)唯一且引用存在的Document_Drafts；累计文档所有草稿副本数。',[
 c(10169,2,'单草稿两副本','同一草稿2份副本也算文档拥有2份，不是不同draft数。',
   dict(doc_parents,Documents=('document_id,document_status_code,document_type_code',[(1,'s','t'),(2,'s','t')]),Document_Drafts=('document_id,draft_number',[(1,1),(2,1)]),Draft_Copies=('document_id,draft_number,copy_number',[(1,1,1),(1,1,2),(2,1,1)])),
   ['document_id','COUNT(*)'],[[1,2]],'文档1草稿1有copy1/2两份；文档2只有一份排除。',ans(10169).replace('COUNT(*)','COUNT(DISTINCT draft_number)')),
 c(10169,3,'跨草稿重复副本号','副本号只在草稿内部唯一，不应跨草稿去重。',
   dict(doc_parents,Documents=('document_id,document_status_code,document_type_code',[(10,'s','t')]),Document_Drafts=('document_id,draft_number',[(10,1),(10,2)]),Draft_Copies=('document_id,draft_number,copy_number',[(10,1,1),(10,2,1)])),
   ['document_id','COUNT(*)'],[[10,2]],'两个草稿分别copy1是两条独立副本记录，文档10共2。',ans(10169).replace('COUNT(*)','COUNT(DISTINCT copy_number)'))])

tpl_parents={'Ref_Template_Types':('Template_Type_Code,Template_Type_Description',[('a','A'),('b','B')])}
add(10170,'Templates有必填version/type/details，Document.template可NULL；按模板ID分组，不按类型合并；唯一冠军。',[
 c(10170,2,'一二三文档模板','冠军应是三文档模板，不是最少文档模板。',
   dict(tpl_parents,Templates=('Template_ID,Version_Number,Template_Type_Code,Template_Details',[(1,1,'a','d'),(2,1,'b','d')]),Documents=('Document_ID,Template_ID',[(1,1),(2,1),(3,1),(4,2),(5,2),(6,None)])),
   ['template_id','Template_Type_Code'],[[1,'a']],'模板1三文档，2两文档，NULL模板文档不连接，1最多。',ans(10170).replace('DESC','ASC')),
 c(10170,3,'同类型不同模板','按模板统计；同类型两个模板各2不应合并超过另一个3文档模板。',
   dict(tpl_parents,Templates=('Template_ID,Version_Number,Template_Type_Code,Template_Details',[(10,1,'a','d'),(11,1,'a','d'),(12,1,'b','d')]),Documents=('Document_ID,Template_ID',[(1,10),(2,10),(3,11),(4,11),(5,12),(6,12),(7,12)])),
   ['template_id','Template_Type_Code'],[[12,'b']],'10/11各2，12有3是冠军；按类型a合4会错误选a模板。',ans(10170).replace('GROUP BY `t1`.`template_id`, `t2`.`Template_Type_Code`','GROUP BY t2.Template_Type_Code'))])

location_parents={'Ref_Document_Types':('Document_Type_Code,Document_Type_Name,Document_Type_Description',[('t','Type','Description')]),'Ref_Calendar':('Calendar_Date',[('2020-01-01',),('2020-02-01',)])}
add(10171,'Document_Locations复合PK含日期，所有document/type/calendar/location FK合法；精确Robin CV，保留多历史关系。',[
 c(10171,2,'同位置不同起始日期','同文档同位置的两个不同日期关系都是结果，不能DISTINCT。',
   dict(location_parents,Ref_Locations=('Location_Code,Location_Name,Location_Description',[('a','Archive','d')]),All_Documents=('Document_ID,Document_Type_Code,Document_Name',[(1,'t','Robin CV')]),Document_Locations=('Document_ID,Location_Code,Date_in_Location_From',[(1,'a','2020-01-01'),(1,'a','2020-02-01')])),
   ['location_name'],[['Archive'],['Archive']],'Robin CV两条合法位置历史均关联Archive，输出两行。',ans(10171).replace('SELECT `t3`.`location_name`','SELECT DISTINCT `t3`.`location_name`')),
 c(10171,3,'精确文档名称','Robin CV Draft前缀不应匹配Robin CV。',
   dict(location_parents,Ref_Locations=('Location_Code,Location_Name,Location_Description',[('a','Main','d'),('b','Draft','d')]),All_Documents=('Document_ID,Document_Type_Code,Document_Name',[(10,'t','Robin CV'),(11,'t','Robin CV Draft')]),Document_Locations=('Document_ID,Location_Code,Date_in_Location_From',[(10,'a','2020-01-01'),(11,'b','2020-02-01')])),
   ['location_name'],[['Main']],'文档10精确匹配到Main，11带后缀不匹配。',ans(10171).replace("= 'Robin CV'","LIKE 'Robin CV%'"))])

statement_parents={'Ref_Document_Types':('Document_Type_Code,Document_Type_Name,Document_Type_Description',[('t','Type','Description')]),'Projects':('Project_ID',[(1,)])}
add(10172,'Statements.Statement_ID引用Documents；Documents有必填type/project父表；Accounts必填statement；唯一最大账户组。',[
 c(10172,2,'最多账户不是ID最大','对账单1三账户、2两账户，排序按数量。',
   dict(statement_parents,Documents=('Document_ID,Document_Type_Code,Project_ID',[(1,'t',1),(2,'t',1)]),Statements=('Statement_ID,Statement_Details',[(1,'Many'),(2,'Few')]),Accounts=('Account_ID,Statement_ID',[(1,1),(2,1),(3,1),(4,2),(5,2)])),
   ['statement_id','statement_details'],[[1,'Many']],'对账单1账户3、2账户2，唯一冠军1。',ans(10172).replace('DESC','ASC')),
 c(10172,3,'NULL对账单说明','NULL说明的对账单也正常计账户数，不能COUNT(details)。',
   dict(statement_parents,Documents=('Document_ID,Document_Type_Code,Project_ID',[(10,'t',1),(11,'t',1)]),Statements=('Statement_ID,Statement_Details',[(10,None),(11,'Other')]),Accounts=('Account_ID,Statement_ID',[(10,10),(11,10),(12,11)])),
   ['statement_id','statement_details'],[[10,None]],'10两账户且说明NULL，11一账户，10最多。',ans(10172).replace('COUNT(*)','COUNT(t2.Statement_Details)'))])

add(10173,'Products价格DECIMAL nullable，AVG全表忽略NULL，严格>平均，结果DISTINCT名称。',[
 c(10173,2,'等于均价排除','0/100/200均价100，严格大于只返回200。',
   {'Products':('Product_ID,Product_Name,Product_Price',[(1,'Low',0),(2,'Equal',100),(3,'High',200),(4,'Unknown',None)])},
   ['Product_Name'],[['High']],'非NULL均价100，Equal恰等平均被排除。',ans(10173).replace(' > ',' >= ')),
 c(10173,3,'重复高价名称去重','两种同名高价产品只输出一个名称，NULL名称可作为结果。',
   {'Products':('Product_ID,Product_Name,Product_Price',[(10,'Low',0),(11,'Same',300),(12,'Same',300),(13,None,300)])},
   ['Product_Name'],[['Same'],[None]],'均价225，三款300都高于平均；Same重复去重一行、NULL名称一行。',ans(10173).replace('SELECT DISTINCT','SELECT'))])

add(10174,'Tourist_Attractions的type/location必填合法FK；按类型代码和描述计数，unique最多组。',[
 c(10174,2,'最多景点类型','三景点类型A胜两景点类型B。',
   {'Locations':('Location_ID',[(1,)]),'Ref_Attraction_Types':('Attraction_Type_Code,Attraction_Type_Description',[('a','A'),('b','B')]),'Tourist_Attractions':('Tourist_Attraction_ID,Attraction_Type_Code,Location_ID',[(1,'a',1),(2,'a',1),(3,'a',1),(4,'b',1),(5,'b',1)])},
   ['Attraction_Type_Description','Attraction_Type_Code'],[['A','a']],'a三条、b两条，a最多。',ans(10174).replace('DESC','ASC')),
 c(10174,3,'NULL类型描述','描述NULL不应阻止景点计数，不能COUNT(description)。',
   {'Locations':('Location_ID',[(10,)]),'Ref_Attraction_Types':('Attraction_Type_Code,Attraction_Type_Description',[('a',None),('b','Other')]),'Tourist_Attractions':('Tourist_Attraction_ID,Attraction_Type_Code,Location_ID',[(10,'a',10),(11,'a',10),(12,'b',10)])},
   ['Attraction_Type_Description','Attraction_Type_Code'],[[None,'a']],'a描述NULL但两条景点，b一条，a最多。',ans(10174).replace('COUNT(*)','COUNT(t1.Attraction_Type_Description)'))])

add(10175,'Campuses.Id唯一，地点/县双条件必须同时匹配；UNION按Campus去重。',[
 c(10175,2,'地点和县同时筛选','Northridge必须Los Angeles县，San Francisco必须同名县。',
   {'Campuses':('Id,Campus,Location,County',[(1,'North','Northridge','Los Angeles'),(2,'SF','San Francisco','San Francisco'),(3,'WrongNorth','Northridge','Other'),(4,'WrongSF','San Francisco','Los Angeles'),(5,'Unknown',None,'Los Angeles')])},
   ['campus'],[['North'],['SF']],'只有ID1/2两套双条件匹配；3/4只有地点正确，NULL也不匹配。',ans(10175).replace("AND `county` = 'Los Angeles'",'')),
 c(10175,3,'跨两条件同名校区去重','不同ID分别符合两分支但同名，UNION只返回一次。',
   {'Campuses':('Id,Campus,Location,County',[(10,'Shared','Northridge','Los Angeles'),(11,'Shared','San Francisco','San Francisco')])},
   ['campus'],[['Shared']],'两个分支各产生Shared一行，UNION去重一行。',ans(10175).replace(' UNION ',' UNION ALL '))])

add(10176,'book_club.Publisher nullable，按图书行数取唯一最多出版社，与culture_company无关。',[
 c(10176,2,'重复书名仍计数','不同book_club_id相同标题仍是独立记录，不能COUNT DISTINCT标题。',
   {'book_club':('book_club_id,Publisher,Book_Title',[(1,'Repeat','Same'),(2,'Repeat','Same'),(3,'Repeat','Same'),(4,'Other','B1'),(5,'Other','B2')])},
   ['publisher'],[['Repeat']],'Repeat三书行、Other两书行；distinct标题1对2会选Other。',ans(10176).replace('COUNT(*)','COUNT(DISTINCT Book_Title)')),
 c(10176,3,'NULL出版社组最大','三个NULL出版社图书比已知出版社两条多。',
   {'book_club':('book_club_id,Publisher',[(10,None),(11,None),(12,None),(13,'Known'),(14,'Known')])},
   ['publisher'],[[None]],'NULL组3、Known2；COUNT(*)选NULL。',ans(10176).replace('COUNT(*)','COUNT(Publisher)'))])

if __name__ == '__main__': emit(out)
