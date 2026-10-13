"""Manually designed boundary datasets for SpiderMan IDs 10017..10031."""
from build_381_395 import c
from design_helpers import PROBLEMS, emit

entries=[]
def add(pid, review, cases):
    entries.append(dict(problemId=pid,title=PROBLEMS[pid]['title'],constraintsReview=review,cases=cases))

add(10017,'按Month分组，严格超过2；happy_hour复合主键允许不同HH_ID。',[
 c(10017,2,'两次与三次边界','恰好2次不能写成>=2',
   {'shop':('Shop_ID',[(1,),(2,)]),'happy_hour':('HH_ID,Shop_ID,Month',[(1,1,'Jan'),(2,1,'Jan'),(3,1,'Feb'),(4,2,'Mar'),(5,2,'Mar'),(6,2,'Mar')])},
   ['MONTH'],[['Mar']],'Jan两条排除，Feb一条排除，Mar三条入选。',PROBLEMS[10017]['answer_sql'].replace('> 2','>= 2')),
 c(10017,3,'空字符串月份分组','三条合法空月份必须通过严格超过2',
   {'shop':('Shop_ID',[(1,)]),'happy_hour':('HH_ID,Shop_ID,Month',[(1,1,''),(2,1,''),(3,1,''),(4,1,'Only')])},
   ['MONTH'],[['']], '空字符串月份三条达到阈值，Only一条排除；Month是复合主键不能使用NULL。',PROBLEMS[10017]['answer_sql'].replace('> 2','> 3'))])

dept_base={'EMPLOYEE':('EMP_NUM',[(1,),(2,),(3,),(4,)]),'DEPARTMENT':('DEPT_CODE,DEPT_NAME,EMP_NUM',[('A','Alpha',1),('B','Beta',2),('C','Other',3)]),'STUDENT':('STU_NUM,STU_GPA,DEPT_CODE',[(1,3.0,'A'),(2,3.0,'A'),(3,4.0,'B'),(4,0.0,'B')])}
add(10018,'按部门名称分组取平均GPA；NULL GPA被AVG忽略；连接学生与部门，唯一冠军。',[
 c(10018,2,'平均值不是最高单值','MAX会错误选择含4分但平均较低的部门',dept_base,
   ['dept_name','AVG(`t1`.`stu_gpa`)'],[['Alpha',3]],'Alpha平均3，Beta平均2但最高单值4；本案冠军Alpha。',PROBLEMS[10018]['answer_sql'].replace('AVG(`t1`.`stu_gpa`)','MAX(t1.stu_gpa)')),
 c(10018,3,'同名部门合并','按部门代码分组会拆开同名部门',
   {'EMPLOYEE':('EMP_NUM',[(10,),(11,),(12,),(13,)]),'DEPARTMENT':('DEPT_CODE,DEPT_NAME,EMP_NUM',[('X','Shared',10),('Y','Shared',11),('Z','Solo',12)]),'STUDENT':('STU_NUM,STU_GPA,DEPT_CODE',[(10,4.0,'X'),(11,0.0,'Y'),(12,3.5,'Z'),(13,3.5,'Z')])},
   ['dept_name','AVG(`t1`.`stu_gpa`)'],[['Solo',3.5]],'Shared两个代码合并平均2，Solo平均3.5；拆代码会错误以X的4分选Shared。',PROBLEMS[10018]['answer_sql'].replace('GROUP BY `t2`.`dept_name`','GROUP BY t1.dept_code,t2.dept_name'))])

add(10019,'按院系名称统计Minor_in关系条数；同名院系应合并；唯一冠军。',[
 c(10019,2,'辅修次数边界','少量辅修不能因学生主修数据计入',
   {'Student':('StuID',[(1,),(2,),(3,),(4,)]),'Department':('DNO,DName',[(1,'One'),(2,'Many')]),'Minor_in':('StuID,DNO',[(1,1),(2,2),(3,2),(4,2)])},
   ['DName'],[['Many']],'One一次，Many三次；只统计Minor_in连接记录。',PROBLEMS[10019]['answer_sql'].replace('ORDER BY COUNT(*) DESC LIMIT 1','HAVING COUNT(*) > 3')),
 c(10019,3,'同名院系合并','按DNO分组会把同名院系拆开',
   {'Student':('StuID',[(10,),(11,),(12,),(13,),(14,),(15,),(16,)]),'Department':('DNO,DName',[(10,'Shared'),(11,'Shared'),(12,'Solo')]),'Minor_in':('StuID,DNO',[(10,10),(11,10),(12,11),(13,11),(14,12),(15,12),(16,12)])},
   ['DName'],[['Shared']],'Shared两个部门各2人合计4，Solo3；正确按名称冠军Shared，错误按ID唯一冠军Solo3。',PROBLEMS[10019]['answer_sql'].replace('GROUP BY `t1`.`DName`','GROUP BY t1.DNO,t1.DName'))])

add(10020,'salary严格低于50000；NULL工资不满足；按sex分组且保留NULL性别组。',[
 c(10020,2,'49999与50000边界','<=会错误包含正好50000',
   {'employee':('Fname,Ssn,Sex,Salary', [('a',1,'M',49999),('b',2,'M',50000),('c',3,'F',100),('d',4,'F',60000)])},
   ['COUNT(*)','sex'],[[1,'F'],[1,'M']],'仅49999与100进入低薪；正好50000排除。',PROBLEMS[10020]['answer_sql'].replace('< 50000','<= 50000')),
 c(10020,3,'NULL性别及工资','COUNT(Sex)会漏掉NULL性别低薪员工',
   {'employee':('Fname,Ssn,Sex,Salary',[('a',10,None,1),('b',11,None,2),('c',12,'M',None),('d',13,'M',3)])},
   ['COUNT(*)','sex'],[[2,None],[1,'M']],'NULL性别两条低薪形成一组；NULL工资不计。',PROBLEMS[10020]['answer_sql'].replace('COUNT(*)','COUNT(`sex`)'))])

add(10021,'employment关系按公司名称统计；同名公司合并，未匹配外键不出现。',[
 c(10021,2,'公司员工数','不能统计people表所有人',
   {'people':('People_ID,Name',[(1,'A'),(2,'B'),(3,'C')]),'company':('Company_ID,Name',[(1,'One'),(2,'Two')]),'employment':('Company_ID,People_ID',[(1,1),(1,2),(2,3)])},
   ['Name','COUNT(*)'],[['One',2],['Two',1]],'One两名、Two一名。',PROBLEMS[10021]['answer_sql'].replace('COUNT(*)','COUNT(DISTINCT t3.Company_ID)')),
 c(10021,3,'同名公司合并','按公司ID分组会输出两行同名公司',
   {'people':('People_ID',[(10,),(11,),(12,),(13,)]),'company':('Company_ID,Name',[(10,'Shared'),(11,'Shared'),(12,'Solo')]),'employment':('Company_ID,People_ID',[(10,10),(11,11),(11,12),(12,13)])},
   ['Name','COUNT(*)'],[['Shared',3],['Solo',1]],'两个Shared公司员工合计3。',PROBLEMS[10021]['answer_sql'].replace('GROUP BY `t3`.`Name`','GROUP BY t3.Company_ID,t3.Name'))])

add(10022,'总部严格超过2家公司；NULL总部按COUNT(*)形成组但没有达到阈值的风险需覆盖。',[
 c(10022,2,'三家公司边界','>=2会错误包含两家公司总部',
   {'Companies':('id,Headquarters',[(1,'Two'),(2,'Two'),(3,'Three'),(4,'Three'),(5,'Three')])},
   ['Headquarters'],[['Three']],'Two两家公司排除，Three三家入选。',PROBLEMS[10022]['answer_sql'].replace('> 2','>= 2')),
 c(10022,3,'NULL总部统计','COUNT(Headquarters)会忽略NULL组；NULL三家公司应按COUNT(*)入选',
   {'Companies':('id,Headquarters',[(10,None),(11,None),(12,None),(13,'One')])},
   ['Headquarters'],[[None]],'NULL总部三家公司达到阈值；One一家公司排除。',PROBLEMS[10022]['answer_sql'].replace('COUNT(*)','COUNT(Headquarters)'))])

add(10023,'只筛2014及以后；按体育场名称+容量分组；唯一冠军。',[
 c(10023,2,'年份边界','>2014会错过2014年演出',
   {'stadium':('Stadium_ID,Name,Capacity',[(1,'Old',10),(2,'New',20)]),'concert':('concert_ID,Stadium_ID,Year',[(1,1,'2014'),(2,1,'2014'),(3,2,'2015'),(4,2,'2016'),(5,1,'2014'),(6,1,'2013')])},
   ['name','capacity'],[['Old',10]],'Old的三场2014有效，2013排除；New两场有效。>=2014唯一Old3，错写>2014唯一New2。',PROBLEMS[10023]['answer_sql'].replace('`t1`.`year` >= 2014','`t1`.`year` > 2014')),
 c(10023,3,'同名不同容量','只按名称分组会合并两个体育场',
   {'stadium':('Stadium_ID,Name,Capacity',[(10,'Shared',100),(11,'Shared',200),(12,'Solo',300)]),'concert':('concert_ID,Stadium_ID,Year',[(1,10,'2014'),(2,10,'2015'),(3,11,'2014'),(4,12,'2014'),(5,12,'2015'),(6,12,'2016'),(7,11,'2016')])},
   ['name','capacity'],[['Solo',300]],'Shared各两场，Solo三场；按名称合并会错误选Shared。',PROBLEMS[10023]['answer_sql'].replace('GROUP BY `t2`.`name`, `t2`.`capacity`','GROUP BY t2.name'))])

add(10024,'先选Police_officers最高县，再返回该县全部城市；并列最高只按LIMIT1的定义取一县。',[
 c(10024,2,'警察数最高而非人口最高','排序字段错误会选择另一个县',
   {'county_public_safety':('County_ID,Name,Police_officers,Population',[(1,'Low',10,10000),(2,'High',20,1000)]),'city':('City_ID,County_ID,Name',[(1,1,'LowCity'),(2,2,'HighCity1'),(3,2,'HighCity2')])},
   ['name'],[['HighCity1'],['HighCity2']],'最高警察数县2有两城返回。',PROBLEMS[10024]['answer_sql'].replace('ORDER BY `Police_officers` DESC','ORDER BY Population DESC')),
 c(10024,3,'一个县多城市','只取一座城市会漏结果',
   {'county_public_safety':('County_ID,Name,Police_officers',[(10,'Winner',99),(11,'Other',1)]),'city':('City_ID,County_ID,Name',[(10,10,'A'),(11,10,'B'),(12,10,'C'),(13,11,'D')])},
   ['name'],[['A'],['B'],['C']],'最高县内全部三城返回。',PROBLEMS[10024]['answer_sql'] + ' LIMIT 1')])

ship_base={'Ref_Document_Types':('document_type_code,document_type_description',[('x','X')]),'Ref_Document_Status':('document_status_code,document_status_description',[('ok','OK')]),'Ref_Shipping_Agents':('shipping_agent_code,shipping_agent_name,shipping_agent_description',[('a','AgentA','A'),('b','AgentB','B')])}
add(10025,'文档计数按代理关系；COUNT(document_id)；仅INNER JOIN后的文档计数。',[
 c(10025,2,'代理文档数','按代理代码字典序会选错',dict(ship_base,Documents=('document_id,document_status_code,document_type_code,shipping_agent_code',[(1,'ok','x','a'),(2,'ok','x','a'),(3,'ok','x','b')])),
   ['shipping_agent_name','COUNT(`Documents`.`document_id`)'],[['AgentA',2]],'AgentA两文档，AgentB一文档。',PROBLEMS[10025]['answer_sql'].replace('ORDER BY COUNT(`Documents`.`document_id`) DESC','ORDER BY COUNT(`Documents`.`document_id`) ASC')),
 c(10025,3,'NULL代理不计入','COUNT(*)或LEFT JOIN会将NULL代理混入',dict(ship_base,Documents=('document_id,document_status_code,document_type_code,shipping_agent_code',[(10,'ok','x','a'),(11,'ok','x',None),(12,'ok','x',None)])),
   ['shipping_agent_name','COUNT(`Documents`.`document_id`)'],[['AgentA',1]],'NULL shipping_agent_code无法连接代理，只有AgentA一条。',PROBLEMS[10025]['answer_sql'].replace('JOIN `Documents`','LEFT JOIN `Documents`').replace('ORDER BY COUNT(`Documents`.`document_id`) DESC','ORDER BY COUNT(`Documents`.`document_id`) ASC'))])

add(10026,'按template_type_code聚合模板关联文档；同类型多模板合并，NULL template不连接。',[
 c(10026,2,'模板类型次数','按模板ID会拆分同类型',
   {'Ref_Template_Types':('Template_Type_Code,Template_Type_Description',[('A','A'),('B','B')]),'Templates':('Template_ID,Version_Number,Template_Type_Code,Template_Details',[(1,1,'A','a'),(2,1,'A','a2'),(3,1,'B','b')]),'Documents':('Document_ID,Template_ID',[(1,1),(2,2),(3,3)])},
   ['template_type_code'],[['A']],'A类型两个文档合并2，B一个。',PROBLEMS[10026]['answer_sql'].replace('ORDER BY COUNT(*) DESC','ORDER BY COUNT(*) ASC')),
 c(10026,3,'无文档模板不能算使用','LEFT JOIN配COUNT(*)会把未使用的模板算成文档',
   {'Ref_Template_Types':('Template_Type_Code,Template_Type_Description',[('A','A'),('B','B')]),'Templates':('Template_ID,Version_Number,Template_Type_Code,Template_Details',[(10,1,'A','a'),(20,1,'B','b1'),(21,1,'B','b2'),(22,1,'B','b3')]),'Documents':('Document_ID,Template_ID',[(10,10),(11,None),(12,None)])},
   ['template_type_code'],[['A']],'只有模板A的一条文档连接；B三份模板均未使用，inner join不纳入。',PROBLEMS[10026]['answer_sql'].replace('JOIN `Documents`','LEFT JOIN `Documents`'))])

add(10027,'角色员工数至少3；NULL角色因NOT NULL不合法，恰好3是边界。',[
 c(10027,2,'三人边界','>3会漏掉恰好三人角色',
   {'Ref_Document_Types':('Document_Type_Code,Document_Type_Name,Document_Type_Description',[('x','X','X')]),'Roles':('Role_Code', [('A',),('B',)]),'Employees':('Employee_ID,Role_Code,Gender_MFU,Date_of_Birth',[(1,'A','M','2000-01-01'),(2,'A','F','2000-01-01'),(3,'A','M','2000-01-01'),(4,'B','M','2000-01-01')])},
   ['role_code'],[['A']], 'A三名入选，B一名排除。',PROBLEMS[10027]['answer_sql'].replace('>= 3','> 3')),
 c(10027,3,'多个达标角色','只取一个角色会漏行',
   {'Ref_Document_Types':('Document_Type_Code,Document_Type_Name,Document_Type_Description',[('x','X','X')]),'Roles':('Role_Code',[('A',),('B',)]),'Employees':('Employee_ID,Role_Code,Gender_MFU,Date_of_Birth',[(10,'A','M','2000-01-01'),(11,'A','M','2000-01-01'),(12,'A','A','2000-01-01'),(13,'B','M','2000-01-01'),(14,'B','M','2000-01-01'),(15,'B','M','2000-01-01'),(16,'B','M','2000-01-01')])},
   ['role_code'],[['A'],['B']],'A三名、B四名均入选。',PROBLEMS[10027]['answer_sql'] + ' LIMIT 1')])

add(10028,'项目文档数严格超过2；按项目ID与详情分组；未连接项目不返回。',[
 c(10028,2,'二三条文档边界','>=2会错误包含两文档项目',
   {'Ref_Document_Types':('Document_Type_Code,Document_Type_Name,Document_Type_Description',[('x','X','X')]),'Projects':('Project_ID,Project_Details',[(1,'Two'),(2,'Three')]),'Documents':('Document_ID,Document_Type_Code,Project_ID',[(1,'x',1),(2,'x',1),(3,'x',2),(4,'x',2),(5,'x',2)])},
   ['project_id','project_details'],[[2,'Three']],'Two两文档排除，Three三文档入选。',PROBLEMS[10028]['answer_sql'].replace('> 2','>= 2')),
 c(10028,3,'同详情不同项目','只按详情分组会合并两个项目',
   {'Ref_Document_Types':('Document_Type_Code,Document_Type_Name,Document_Type_Description',[('x','X','X')]),'Projects':('Project_ID,Project_Details',[(10,'Shared'),(11,'Shared'),(12,'Solo')]),'Documents':('Document_ID,Document_Type_Code,Project_ID',[(1,'x',10),(2,'x',10),(3,'x',10),(4,'x',11),(5,'x',12),(6,'x',12),(7,'x',12)])},
   ['project_id','project_details'],[[10,'Shared'],[12,'Solo']],'Shared项目10三条入选，项目11一条排除；Solo三条入选。',PROBLEMS[10028]['answer_sql'].replace('> 2','> 3').replace('GROUP BY `t1`.`project_id`, `t1`.`project_details`','GROUP BY t1.project_details'))])

add(10029,'工作坊组按地址城市统计，INNER JOIN仅统计有组地址；同城多个地址合并。',[
 c(10029,2,'同城地址合并','按Address_ID分组会拆分城市',
   {'Ref_Payment_Methods':('payment_method_code',[('cash',)]),'Ref_Service_Types':('Service_Type_Code',[('s',)]),'Addresses':('Address_ID,City_Town',[(1,'Town'),(2,'Town'),(3,'Other')]),'Marketing_Regions':('Marketing_Region_Code,Marketing_Region_Name,Marketing_Region_Descriptrion',[('m','M','M')]),'Drama_Workshop_Groups':('Workshop_Group_ID,Address_ID,Currency_Code,Marketing_Region_Code',[(1,1,'USD','m'),(2,2,'USD','m'),(3,3,'USD','m')])},
   ['City_Town','COUNT(*)'],[['Other',1],['Town',2]],'Town两地址各一个组合计2，Other1。',PROBLEMS[10029]['answer_sql'].replace('GROUP BY `t1`.`City_Town`','GROUP BY t1.Address_ID,t1.City_Town')),
 c(10029,3,'无组城市不返回','LEFT JOIN会错误返回无工作坊城市',
   {'Ref_Payment_Methods':('payment_method_code',[('cash',)]),'Ref_Service_Types':('Service_Type_Code',[('s',)]),'Addresses':('Address_ID,City_Town',[(10,'Active'),(11,'Empty')]),'Marketing_Regions':('Marketing_Region_Code,Marketing_Region_Name,Marketing_Region_Descriptrion',[('m','M','M')]),'Drama_Workshop_Groups':('Workshop_Group_ID,Address_ID,Currency_Code,Marketing_Region_Code',[(10,10,'USD','m')])},
   ['City_Town','COUNT(*)'],[['Active',1]],'Empty地址没有工作坊，inner join排除。',PROBLEMS[10029]['answer_sql'].replace('JOIN `Drama_Workshop_Groups`','LEFT JOIN `Drama_Workshop_Groups`'))])

add(10030,'景点访问数按景点ID与名称分组，恰好2次入选；重复游客访问也算记录。',[
 c(10030,2,'一次两次边界','>2会漏掉恰好2次景点',
   {'Ref_Attraction_Types':('Attraction_Type_Code', [('a',)]),'Locations':('Location_ID',[(1,),(2,)]),'Visitors':('Tourist_ID',[(1,),(2,)]),'Tourist_Attractions':('Tourist_Attraction_ID,Attraction_Type_Code,Location_ID,Name',[(1,'a',1,'One'),(2,'a',2,'Two')]),'Visits':('Visit_ID,Tourist_Attraction_ID,Tourist_ID,Visit_Date,Visit_Details',[(1,1,1,'2020-01-01','x'),(2,2,1,'2020-01-01','x'),(3,2,2,'2020-01-02','x')])},
   ['Name','Tourist_Attraction_ID'],[['Two',2]],'One一次排除，Two两次入选。',PROBLEMS[10030]['answer_sql'].replace('>= 2','> 2')),
 c(10030,3,'同名景点按ID区分','只按名称分组会错误合并两个一次访问景点',
   {'Ref_Attraction_Types':('Attraction_Type_Code',[('a',)]),'Locations':('Location_ID',[(10,),(11,)]),'Visitors':('Tourist_ID',[(10,),(11,)]),'Tourist_Attractions':('Tourist_Attraction_ID,Attraction_Type_Code,Location_ID,Name',[(10,'a',10,'Shared'),(11,'a',11,'Shared')]),'Visits':('Visit_ID,Tourist_Attraction_ID,Tourist_ID,Visit_Date,Visit_Details',[(10,10,10,'2020-01-01','x'),(11,11,11,'2020-01-01','x')])},
   ['Name','Tourist_Attraction_ID'],[],'两个不同景点各一次，按ID分组均不达标；按名称合并会错误返回Shared。',PROBLEMS[10030]['answer_sql'].replace('GROUP BY `t1`.`Name`, `t2`.`Tourist_Attraction_ID`','GROUP BY t1.Name'))])

add(10031,'比较2002年各校区教师数与Orange县校区最大值，严格大于；Faculty为REAL。',[
 c(10031,2,'严格超过Orange最大值','>=会错误包含与Orange最大值相等校区',
   {'Campuses':('Id,Campus,County',[(1,'OrangeA','Orange'),(2,'OrangeB','Orange'),(3,'Other','Other')]),'faculty':('Campus,Year,Faculty',[(1,2002,10),(2,2002,20),(3,2002,20)])},
   ['campus'],[],'Orange最大20，Other20不严格大于，实际为空结果；本案测试严格大于。',PROBLEMS[10031]['answer_sql'].replace('> (SELECT MAX','>= (SELECT MAX')),
 c(10031,3,'过滤年份与县','不筛年份或县会错误改变比较基准',
   {'Campuses':('Id,Campus,County',[(10,'O1','Orange'),(11,'O2','Orange'),(12,'Winner','Other'),(13,'OtherYear','Other')]),'faculty':('Campus,Year,Faculty',[(10,2002,5),(11,2002,8),(12,2002,9),(13,2001,100)])},
   ['campus'],[['Winner']],'Orange 2002最大8，Winner2002为9入选；OtherYear不因100影响。',PROBLEMS[10031]['answer_sql'].replace("WHERE `t2`.`year` = 2002",''))])

if __name__=='__main__': emit(entries)
