from design_helpers import PROBLEMS,case,problem,emit
out=[]
def add(pid,review,ds,**extra): out.append(problem(pid,review,[case(pid,i+2,*d) for i,d in enumerate(ds)],**extra))

add(105,'用户/行程ID唯一；距离非负，用户同名允许；所有用户包括无行程用户都输出，等距按姓名。',[
 ('等距排序及无行程','相同行程距离累计，两用户同距按姓名，无行程0。',{'Users':[(1,'Z'),(2,'A'),(3,'Idle')],'Rides':[(1,1,5),(2,1,5),(3,2,10)]},['name','travelled_distance'],[['A',10],['Z',10],['Idle',0]],'Z5+5=10，A10，Idle0；A先Z。',PROBLEMS[105]['answer_sql'].replace('SUM(Rides.distance)','SUM(DISTINCT Rides.distance)'),'相同距离的独立行程被去重Z变5。'),
 ('同名用户不能合并','两个Same独立累计并各输出，无行程Same与有行程Same不同。',{'Users':[(1,'Same'),(2,'Same')],'Rides':[(1,1,7)]},['name','travelled_distance'],[['Same',7],['Same',0]],'用户1七，用户2零，两行。',PROBLEMS[105]['answer_sql'].replace('GROUP BY Users.id','GROUP BY Users.name'),'同名合并只剩一行。')])

add(107,'NPV/Queries组合键(id,year)唯一；不同年独立查询，缺失返回0；NPV可零负。',[
 ('同ID多年度与缺失年份','连接必须同时匹配id与year。',{'NPV':[(1,2019,10),(1,2020,-5)],'Queries':[(1,2019),(1,2020),(1,2021)]},['id','year','npv'],[[1,2019,10],[1,2020,-5],[1,2021,0]],'2019十，2020负五，2021缺失0。',PROBLEMS[107]['answer_sql'].replace('USING (id, year)','USING (id)'),'只按ID连接跨年乘积。'),
 ('NPV空表和不同查询ID','所有查询均保留且0。',{'Queries':[(1,2020),(9,2020)]},['id','year','npv'],[[1,2020,0],[9,2020,0]],'两查询均无匹配返回0。',PROBLEMS[107]['answer_sql'].replace('LEFT JOIN','INNER JOIN'),'空NPV丢全部查询。')])

hist="SELECT '[0-5>' bin,COUNT(CASE WHEN duration>=0 AND duration<300 THEN 1 END) total FROM Sessions UNION ALL SELECT '[5-10>',COUNT(CASE WHEN duration>=300 AND duration<600 THEN 1 END) FROM Sessions UNION ALL SELECT '[10-15>',COUNT(CASE WHEN duration>=600 AND duration<900 THEN 1 END) FROM Sessions UNION ALL SELECT '15 or more',COUNT(CASE WHEN duration>=900 THEN 1 END) FROM Sessions"
add(108,'session_id唯一、duration非负秒数；半开分段[0,300)、[300,600)、[600,900)、[900,+∞)。',[
 ('所有区间临界秒数','0、299、300、599、600、899、900分别按半开边界分组。',{'Sessions':[(1,0),(2,299),(3,300),(4,599),(5,600),(6,899),(7,900)]},['bin','total'],[['[0-5>',2],['[5-10>',2],['[10-15>',2],['15 or more',1]],'首三桶各2，末桶900一条。',PROBLEMS[108]['answer_sql'],'旧闭边界错误首桶3、末桶0。'),
 ('没有任何会话仍保留四零桶','COUNT空集合为0，应不是SUM空集合NULL。',{},['bin','total'],[['[0-5>',0],['[5-10>',0],['[10-15>',0],['15 or more',0]],'无会话，四个固定桶各0。',PROBLEMS[108]['answer_sql'],'SUM空表返回NULL而非四个0。')],referenceIssue='原答案将300/600/900归入前桶，与题目半开区间不符；空会话SUM返回NULL也不符零桶。',proposedAnswerSql=hist)

a110=PROBLEMS[110]['answer_sql']+' ORDER BY sale_date'
add(110,'(日期,水果)唯一，每个测试日期都有两种水果；水果仅apples/oranges，销量非负，差值可负。',[
 ('負差与零差及逆序日期','负差不得取绝对值，结果明确日期排序。',{'Sales':[('2020-01-03','apples',5),('2020-01-03','oranges',5),('2020-01-01','oranges',10),('2020-01-01','apples',1)]},['sale_date','diff'],[['2020-01-01',-9],['2020-01-03',0]],'Jan1为1-10=-9，Jan3为5-5=0。',a110.replace("SUM(IF(fruit = 'apples', sold_num, -sold_num))","ABS(SUM(IF(fruit = 'apples', sold_num, -sold_num)))"),'绝对值丢失负差。'),
 ('一方零销量','零销量不能漏行，苹果数量为正时差正，苹果0时差负。',{'Sales':[('2020-02-01','apples',0),('2020-02-01','oranges',7),('2020-02-02','apples',9),('2020-02-02','oranges',0)]},['sale_date','diff'],[['2020-02-01',-7],['2020-02-02',9]],'Feb1=0-7，Feb2=9-0。',a110.replace("fruit = 'apples'","fruit = 'oranges'"),'把差值方向反过来。')],referenceIssue='原参考缺少要求日期排序的ORDER BY。',proposedAnswerSql=a110)

add(112,'点id唯一，坐标整数；要求两坐标差均非零，p1<p2只列一次，负坐标合法。',[
 ('同轴点与多个等面积矩形','同x或同y排除，面积并列按id排序。',{'Points':[(3,0,2),(1,0,0),(2,2,2),(4,2,0)]},['p1','p2','area'],[[1,2,4],[3,4,4]],'只有对角1/2、3/4两对非零，均面积4，先1/2。',PROBLEMS[112]['answer_sql'].replace('AND P1.y_value != P2.y_value',''),'同y配对被包含面积0。'),
 ('负坐标使乘积符号可能负','面积为绝对值积，按面积大到小。',{'Points':[(1,-2,3),(2,1,-1),(3,2,5)]},['p1','p2','area'],[[1,2,12],[1,3,8],[2,3,6]],'1/2=3*4=12；1/3=4*2=8；2/3=1*6=6。',PROBLEMS[112]['answer_sql'].replace('ABS(P1.x_value - P2.x_value) * ABS(P1.y_value - P2.y_value)','(P1.x_value - P2.x_value) * (P1.y_value - P2.y_value)'),'负差相乘符号错误面积负。')])

weekcols=['Category','Monday','Tuesday','Wednesday','Thursday','Friday','Saturday','Sunday']
add(114,'商品id唯一，订单(order_id,item_id)唯一，订单产品存在；WEEKDAY周一为0；无订单类别输出七个0。',[
 ('整周各日与无订单类别','周日周一不能偏移，七列各有确定数值。',{'Items':[('1','One','A'),('2','Idle','B')],'Orders':[(i+1,1,'2020-06-'+str(i+1).zfill(2),'1',i+1) for i in range(7)]},weekcols,[['A',1,2,3,4,5,6,7],['B',0,0,0,0,0,0,0]],'Jun1周一至Jun7周日各1至7，B无订单0。',PROBLEMS[114]['answer_sql'].replace('WEEKDAY(Orders.order_date)','DAYOFWEEK(Orders.order_date)'),'DAYOFWEEK周日起1造成列位偏移。'),
 ('同类别多商品跨周同日累计','同类别周一各商品及不同周累计，数量而非订单数。',{'Items':[('1','One','A'),('2','Two','A')],'Orders':[(1,1,'2020-06-01','1',2),(1,1,'2020-06-01','2',3),(2,1,'2020-06-08','1',4)]},weekcols,[['A',9,0,0,0,0,0,0]],'周一总2+3+4=9，其余0。',PROBLEMS[114]['answer_sql'].replace('GROUP BY 1','GROUP BY Items.item_id'),'按商品分组而非类别产生两个A行。')])

a115=PROBLEMS[115]['answer_sql']+' ORDER BY sell_date'
add(115,'表允许重复，产品字符串长度≤20；按日期各自去重并字典序逗号连接，结果日期升序。',[
 ('重复销售与产品字典序','名字输入乱序但连接必须排序去重。',{'Activities':[('2020-01-02','Z'),('2020-01-01','Z'),('2020-01-01','A'),('2020-01-01','Z'),('2020-01-01','B')]},['sell_date','num_sold','products'],[['2020-01-01',3,'A,B,Z'],['2020-01-02',1,'Z']],'Jan1不同A/B/Z共3，Jan2Z共1。',a115.replace('COUNT(DISTINCT product)','COUNT(product)').replace('GROUP_CONCAT(DISTINCT product','GROUP_CONCAT(product'),'重复Z被多算且输出重复名字。'),
 ('相同产品跨日期分别计数','不能全表去重产品，日期边界跨年。',{'Activities':[('2020-12-31','A'),('2021-01-01','A'),('2021-01-01','B')]},['sell_date','num_sold','products'],[['2020-12-31',1,'A'],['2021-01-01',2,'A,B']],'Dec31A1，Jan1A/B2，各自统计。',a115.replace('GROUP BY 1','GROUP BY product'),'按产品而非日期分组。')],referenceIssue='原答案无sell_date升序ORDER BY。',proposedAnswerSql=a115)

add(116,'内容id唯一、节目(日期,id)唯一；适宜Y且Movies且2020Jun三条件同时满足，输出电影名去重。',[
 ('月界重复播放及排除电视剧','同电影Jun1/30播放仅一名，Series即使Y也排除。',{'Content':[('1','Film','Y','Movies'),('2','Series','Y','Series'),('3','Adult','N','Movies')],'TVProgram':[('2020-06-01',1,'C'),('2020-06-30',1,'C'),('2020-06-02',2,'C'),('2020-06-03',3,'C')]},['title'],[['Film']],'Film两次播放去重；Series非电影、Adult非儿童均排除。',PROBLEMS[116]['answer_sql'].replace('SELECT DISTINCT','SELECT'),'重复播放导致Film两行。'),
 ('相同月份不同年份与前后月','目标是2020Jun，非所有年份六月或当前时间。',{'Content':[('1','Outside','Y','Movies'),('2','Inside','Y','Movies')],'TVProgram':[('2019-06-01',1,'C'),('2020-05-31',1,'C'),('2020-07-01',1,'C'),('2020-06-30',2,'C')]},['title'],[['Inside']],'只有Inside在2020Jun；Outside三个日期都不符合。',PROBLEMS[116]['answer_sql'].replace("DATE_FORMAT(TVProgram.program_date, '%Y-%m') = '2020-06'","MONTH(TVProgram.program_date)=6"),'仅月份判断引入2019六月Outside。')])

add(117,'国家码3位字符串含前导0，Person.id和country_code唯一；无自身通话但可重复；每国按双方参与通话计算均值，严格大于全球。',[
 ('仅作为被叫方与前导零国家码','被叫也须统计，不能仅按caller计算国家平均。',{'Country':[('Low','002'),('High','001')],'Person':[(1,'p1','001-0000001'),(2,'p2','002-0000002'),(3,'p3','002-0000003')],'Calls':[(2,1,100),(2,3,10)]},['country'],[['High']],'全球(100+10)/2=55；High只参与100>55；Low参与100+10+10均40≤55。',PROBLEMS[117]['answer_sql'].replace('Person.id IN (Calls.caller_id, Calls.callee_id)','Person.id=Calls.caller_id'),'High只被叫，被漏掉。'),
 ('所有国家等于全球均值','严格大于不是大于等于。',{'Country':[('A','001'),('B','002')],'Person':[(1,'a','001-0000001'),(2,'b','002-0000002')],'Calls':[(1,2,50),(1,2,50)]},['country'],[],'各国均50，全球50，无国家严格更高。',PROBLEMS[117]['answer_sql'].replace('AVG(Calls.duration) >','AVG(Calls.duration) >='),'等于阈值的两国被错误返回。')])

add(118,'顾客/产品/订单ID唯一，数量正、价格非负；2020Jun和Jul各至少100，两月都必须满足。',[
 ('恰好100与两月合计不足逐月条件','不能两月总200代替每月100。',{'Customers':[(1,'Exact','US'),(2,'Uneven','US')],'Product':[(1,'P',1)],'Orders':[(1,1,1,'2020-06-30',100),(2,1,1,'2020-07-01',100),(3,2,1,'2020-06-01',200),(4,2,1,'2020-07-31',1)]},['customer_id','name'],[[1,'Exact']],'Exact各100达标；UnevenJune200July1不达。',PROBLEMS[118]['answer_sql'].replace('AND SUM(','OR SUM('),'OR让仅June满足者也通过。'),
 ('数量乘价格与外年订单','每月金额按quantity*price，外年June不能满足2020June。',{'Customers':[(1,'Good','US'),(2,'Old','US')],'Product':[(1,'P',25)],'Orders':[(1,1,1,'2020-06-01',4),(2,1,1,'2020-07-01',4),(3,2,1,'2019-06-01',4),(4,2,1,'2020-07-01',4)]},['customer_id','name'],[[1,'Good']],'Good两月4*25=100；Old2020June0，无效。',PROBLEMS[118]['answer_sql'].replace('Orders.quantity * price','price'),'忽略数量，每月错误只25，漏Good。')])

add(121,'订单ID唯一且每顾客每天至多一笔；同名客户允许；取每客户最近三笔，零订单客户不输出。',[
 ('四笔与一笔及零笔客户','最近三按日期不按order_id，少于3全部返回。',{'Customers':[(1,'A'),(2,'B'),(3,'Idle')],'Orders':[(99,'2020-01-01',1,1),(1,'2020-01-02',1,1),(2,'2020-01-03',1,1),(3,'2020-01-04',1,1),(4,'2020-01-01',2,1)]},['customer_name','customer_id','order_id','order_date'],[['A',1,3,'2020-01-04'],['A',1,2,'2020-01-03'],['A',1,1,'2020-01-02'],['B',2,4,'2020-01-01']],'A排除最老99，保留3/2/1；B一笔4；Idle零笔。',PROBLEMS[121]['answer_sql'].replace('ORDER BY order_date DESC','ORDER BY order_id DESC'),'错误保留大ID最老99，漏新ID1。'),
 ('同名客户各自排名','同名不能共享前三笔配额。',{'Customers':[(2,'Same'),(1,'Same')],'Orders':[(1,'2020-01-01',1,1),(2,'2020-01-02',1,1),(3,'2020-01-01',2,1),(4,'2020-01-02',2,1)]},['customer_name','customer_id','order_id','order_date'],[['Same',1,2,'2020-01-02'],['Same',1,1,'2020-01-01'],['Same',2,4,'2020-01-02'],['Same',2,3,'2020-01-01']],'每客户两笔全留，名称同按ID1/2，再日期降序。',PROBLEMS[121]['answer_sql'].replace('PARTITION BY customer_id',''),'全表排名只留3笔，不是每顾客。')])

add(122,'销售id唯一；前后普通空格可有且大小写混合；保留内部空格，按规范化名称和年月统计并排序。',[
 ('前后空格混合大小写同月归一','trim之后同产品两笔应合并；不同月独立。',{'Sales':[(1,'  AbC ','2000-01-01'),(2,'abc','2000-01-31'),(3,' ABC','2000-02-01')]},['product_name','sale_date','total'],[['abc','2000-01',2],['abc','2000-02',1]],'前后空格去除并小写均abc，Jan2/Feb1。',PROBLEMS[122]['answer_sql'].replace('LOWER(TRIM(product_name))','LOWER(product_name)'),'不trim会保留空格，输出不同名称和分组。'),
 ('内部空格必须保留及跨年','只删前后空格，不将red shoe改为redshoe。',{'Sales':[(1,' Red Shoe ','2000-12-31'),(2,'REDSHOE','2000-12-31'),(3,'red shoe','2001-01-01')]},['product_name','sale_date','total'],[['red shoe','2000-12',1],['red shoe','2001-01',1],['redshoe','2000-12',1]],'red shoe有内部空格为独立名称，先两个月，再redshoe。',PROBLEMS[122]['answer_sql'].replace('LOWER(TRIM(product_name))',"LOWER(REPLACE(product_name,' ',''))"),'删除内部空格错误合并两个产品。')])

add(123,'主键唯一、客户产品均存在；同产品同客户同日最多一次但不同客户可同日购买；最新日所有订单保留。',[
 ('最新日并列与无订单产品','同一天两客户订单都需保留，未售产品不输出。',{'Customers':[(1,'A'),(2,'B')],'Products':[(1,'P',1),(2,'Idle',1)],'Orders':[(1,'2020-01-01',1,1),(2,'2020-01-02',1,1),(3,'2020-01-02',2,1)]},['product_name','product_id','order_id','order_date'],[['P',1,2,'2020-01-02'],['P',1,3,'2020-01-02']],'P最新Jan2订单2/3均留；Idle无订单不输出。',PROBLEMS[123]['answer_sql'].replace('RANK()','ROW_NUMBER()'),'ROW_NUMBER只保留并列最新一条。'),
 ('同名产品各有独立最新日期','排名按产品ID不是名称，并列名称按产品ID及订单ID。',{'Customers':[(1,'A')],'Products':[(1,'Same',1),(2,'Same',1)],'Orders':[(1,'2020-01-01',1,1),(2,'2020-01-02',1,2)]},['product_name','product_id','order_id','order_date'],[['Same',1,1,'2020-01-01'],['Same',2,2,'2020-01-02']],'产品1最新Jan1、产品2Jan2，各输出，ID1先2。',PROBLEMS[123]['answer_sql'].replace('PARTITION BY Products.product_id','PARTITION BY Products.product_name'),'同名排名合并，漏产品1。')])

add(125,'订单ID唯一，金额20不合格，月份含年，顾客同月多单只计一客户。',[
 ('金额20与21和同客户多单','严格大于20，订单与客户数量不同。',{'Orders':[(1,'2020-01-01',1,20),(2,'2020-01-02',2,21),(3,'2020-01-03',2,30),(4,'2020-02-01',1,20)]},['month','order_count','customer_count'],[['2020-01',2,1]],'Jan仅订单2/3合格，两单同客户2；Feb无合格不输出。',PROBLEMS[125]['answer_sql'].replace('invoice > 20','invoice >= 20'),'把20计入，错误额外客户和月份。'),
 ('相同月跨年顾客重计','跨年同月不能合并。',{'Orders':[(1,'2020-12-31',1,99),(2,'2021-12-01',1,99),(3,'2021-12-02',2,99)]},['month','order_count','customer_count'],[['2020-12',1,1],['2021-12',2,2]],'2020Dec1单1客；2021Dec2单2客。',PROBLEMS[125]['answer_sql'].replace("DATE_FORMAT(order_date, '%Y-%m')",'MONTH(order_date)'),'年份消失合成一组。')])

add(126,'Warehouse(name,product_id)唯一，产品ID唯一且库存商品存在；尺寸正，units非负允许0。',[
 ('数量乘三维体积','多个商品合计与同商品不同仓库各自计算。',{'Products':[(1,'P',2,3,4),(2,'Q',1,1,1)],'Warehouse':[('A',1,2),('A',2,3),('B',1,1)]},['warehouse_name','volume'],[['A',51],['B',24]],'P每件24，Q1；A2*24+3=51，B24。',PROBLEMS[126]['answer_sql'].replace('Warehouse.units * Products.width','Products.width'),'遗漏件数使A25。'),
 ('零库存仓库仍输出与大体积','体积可超32位但在64位范围，零库存为0。',{'Products':[(1,'Big',2000,2000,2000)],'Warehouse':[('Zero',1,0),('Big',1,2)]},['warehouse_name','volume'],[['Zero',0],['Big',16000000000]],'每件8e9，Big两件16e9；Zero0。',PROBLEMS[126]['answer_sql'].replace('GROUP BY 1','WHERE Warehouse.units>0 GROUP BY 1'),'按库存正数过滤丢Zero仓库。')])
emit(out)
