#!/usr/bin/env python3
"""Individually designed boundary cases for inventory offsets250..264."""
import json
import re
from pathlib import Path
from design_low_edge_cases import fixture

SOURCE={p['id']:p for p in json.loads(Path('staging/three-case-problems.json').read_text())['problems']}
DESIGNS=[]
def add(pid, review, cases, corrected=None, reason=None):
    p=SOURCE[pid]; entry={'problemId':pid,'title':p['title'],'constraintsReview':review,'cases':[]}
    if corrected:
        entry.update(proposedAnswerSql=corrected,answerCorrectionReason=reason)
    for ordinal,(label,tables,cols,rows,derivation,wrong,why) in enumerate(cases,2):
        rows=[[v.replace(' ','T') if isinstance(v,str) and re.fullmatch(r'\d{4}-\d{2}-\d{2} \d{2}:\d{2}:\d{2}',v) else v for v in row] for row in rows]
        if isinstance(wrong,tuple):
            old,new=wrong
            assert old in p['answer_sql'],(pid,old)
            wrong=p['answer_sql'].replace(old,new)
        entry['cases'].append(dict(ordinal=ordinal,label=label,initSql=fixture(p,tables),expectedColumns=cols,expectedRows=rows,rationale=derivation,expectedDerivation=derivation,wrongSql=wrong,whyWrong=why))
    DESIGNS.append(entry)

def ratings(groups):
    return [(i+1,b,'Reader'+str(i+1),1,r) for i,(b,r) in enumerate((b,r) for b,rs in groups for r in rs)]

books=[(1,'Alpha','A','Fiction',100),(2,'Zeta','B','Fiction',100),(3,'Short','C','History',100)]
add(315,'Unique book/session IDs, valid book references, ratings1..5 and positive page counts; all readers distinct. Filter raw polarization ratio before rounding.',[
 ('五次和60%端点与排序',{'books':books,'reading_sessions':ratings([(1,[1,4,5,3,3]),(2,[2,4,4,3,3]),(3,[1,5,1,5])])},['book_id','title','author','genre','pages','rating_spread','polarization_score'],[[2,'Zeta','B','Fiction',100,2,.6],[1,'Alpha','A','Fiction',100,4,.6]],'Books1/2 each3extremeof5=.60; equalratiossortZetabeforeAlpha. Book3only4sessions excluded.',('COUNT(*) >= 5','COUNT(*) > 5'),'Five sessions are sufficient.'),
 ('仅单侧极端与舍入越界',{'books':books[:2],'reading_sessions':ratings([(1,[1,5]*14+[1]*9+[3]*25),(2,[4,4,4,4,4])])},['book_id','title','author','genre','pages','rating_spread','polarization_score'],[],'Book1has37extremeof62=.596774<.6 althoughrounded.60; book2onlyhighratingslacksalowrating.',SOURCE[315]['answer_sql'],'Rounding before the 60% filter falsely accepts37/62.')],SOURCE[315]['answer_sql'].replace('AND ROUND(SUM(CASE WHEN rs.session_rating >= 4 OR rs.session_rating <= 2 THEN 1 ELSE 0 END) / COUNT(*), 2) >= 0.60','AND SUM(CASE WHEN rs.session_rating >= 4 OR rs.session_rating <= 2 THEN 1 ELSE 0 END) / COUNT(*) >= 0.60'),'Requirement is at least60% extreme sessions;37/62 is below60% despite rounding to0.60.')

def tx(customer,types,dates,start=1):
    return [(start+i,customer,d,1,t) for i,(t,d) in enumerate(zip(types,dates))]
add(316,'Unique transaction IDs; valid purchase/refund enums, positive decimal amounts and calendar dates. Active span includes all transactions.',[
 ('三次购买和三十天恰好达标',{'customer_transactions':tx(9,['purchase']*3,['2024-01-01','2024-01-02','2024-01-31'])+tx(2,['purchase']*3,['2024-01-01','2024-01-02','2024-01-30'],10)},['customer_id'],[[9]],'Customer9span30daysand3purchases,no refunds qualifies; customer2span29daysfails.',('>= 30','> 30'),'Exactly30 days is eligible.'),
 ('退款率20%严格排除与小于20%',{'customer_transactions':tx(1,['purchase']*4+['refund'],['2024-01-01']*4+['2024-02-01'])+tx(2,['purchase']*5+['refund'],['2024-01-01']*5+['2024-02-01'],10)},['customer_id'],[[2]],'Customer1refund1/5=.2excluded; customer2refund1/6<.2qualifiesand31daysoverallspan.',('< 0.20','<= 0.20'),'Refund rate must be strictly below20%.')])

def session(s,uid,scrolls,clicks,minutes,purchase=False,start=1):
    rows=[(start,uid,'2024-01-01 00:00:00','app_open',s,None)]
    kinds=['scroll']*scrolls+['click']*clicks+(['purchase'] if purchase else[])
    rows.extend((start+i+1,uid,'2024-01-01 00:01:00',t,s,1 if t in('scroll','purchase')else None) for i,t in enumerate(kinds))
    rows.append((start+len(kinds)+1,uid,f'2024-01-01 00:{minutes:02d}:00','app_close',s,None))
    return rows
add(317,'Unique event IDs, one owner per session, valid event enums and event_value NULL for non-scroll/non-purchase. Integral minute spans avoid unspecified duration truncation.',[
 ('三十分钟严格门槛',{'app_events':session('a',1,5,0,30)+session('b',2,5,0,31,start=100)},['session_id','user_id','session_duration','scroll_count'],[['b',2,31,5]],'Sessionaexact30fails; b31minutes5scroll0clickqualifies.',('session_duration > 30','session_duration >= 30'),'Duration must exceed30minutes.'),
 ('点击比20%与购买排除',{'app_events':session('a',1,5,1,31)+session('b',2,6,1,32,start=100)+session('c',3,7,0,33,True,start=200)},['session_id','user_id','session_duration','scroll_count'],[['b',2,32,6]],'a1/5=.20fails;b1/6<.20passes;c haspurchasefailsdespite7scrolls.',('< 0.20','<= 0.20'),'The20% click ratio is not eligible.')])

def orders(uid,times,ratings,start=1):
    return [(start+i,uid,'2024-01-01 '+t,1,'card',r) for i,(t,r) in enumerate(zip(times,ratings))]
add(318,'Unique order IDs; valid payment enums, nonnegative amounts, ratingsNULL or1..5. Peak windows include11/14/18/21 endpoints; NULL ratings ignored in average.',[
 ('时间端点60%及半数评价',{'restaurant_orders':orders(1,['11:00:00','14:00:00','18:00:00','10:59:59','21:00:01'],[4,4,4,None,None])+orders(2,['18:00:00','21:00:00','10:00:00','09:00:00'],[5,5,None,None],10)},['customer_id','total_orders','peak_hour_percentage','average_rating'],[[1,5,60,4]],'Customer1threeoffivepeakand3/5ratedavg4passes; customer2only2/4peakfails.',("BETWEEN '11:00:00' AND '14:00:00'","BETWEEN '11:00:01' AND '13:59:59'"),'Peak endpoints must count.'),
 ('50%评价端点及同分用户倒序',{'restaurant_orders':orders(1,['11:00:00']*4,[5,5,None,None])+orders(9,['18:00:00']*4,[5,5,None,None],10)+orders(3,['11:00:00']*3,[5,None,None],20)},['customer_id','total_orders','peak_hour_percentage','average_rating'],[[9,4,100,5],[1,4,100,5]],'Users9and1both4orders50%ratedavg5passand9sortsfirst; user3only1/3ratedfails.',('>= 0.5','> 0.5'),'Half of orders rated is sufficient.')])
add(321,'Unique(user_id,prompt), tokensnonnegativeint and prompt strings within255characters.',[
 ('平均值相等不算高于与三条端点',{'prompts':[(1,'a',10),(1,'b',10),(1,'c',10),(2,'a',0),(2,'b',10),(2,'c',20),(3,'a',100),(3,'b',200)]},['user_id','prompt_count','avg_tokens'],[[2,3,10]],'User1all10hasnomaxaboveaverage; user2avg10max20passes; user3only2prompts.',('MAX(tokens) > AVG(tokens)','MAX(tokens) >= AVG(tokens)'),'Equal token counts never exceed their mean.'),
 ('小数均值和同分排序',{'prompts':[(9,'a',0),(9,'b',1),(9,'c',1),(1,'a',0),(1,'b',1),(1,'c',1),(2,'a',0),(2,'b',1),(2,'c',2)]},['user_id','prompt_count','avg_tokens'],[[2,3,1],[1,3,.67],[9,3,.67]],'User2mean1first; users1/9mean2/3rounded.67sortIDsascending.',('user_id ASC','user_id DESC'),'Equal average users require ascendingID.')])
add(322,'Unique(user_id,content_id), nonNULL reactionstrings. Distinct contents fulfill minimum5 independently of type counts.',[
 ('五内容与60%端点',{'reactions':[(1,1,'love'),(1,2,'love'),(1,3,'love'),(1,4,'like'),(1,5,'sad'),(2,1,'love'),(2,2,'love'),(2,3,'love'),(2,4,'love')]},['user_id','dominant_reaction','reaction_ratio'],[[1,'love',.6]],'User1love3/5=.6passes; user2fourcontentsfailsdespite100%love.',('>= 0.60','> 0.60'),'Exactly60% is sufficient.'),
 ('最大反应仅半数和排序',{'reactions':[(9,i,'sad')for i in range(1,6)]+[(1,i,'like'if i<5 else'love')for i in range(1,6)]+[(2,i,'love'if i<=3 else'sad')for i in range(1,7)]},['user_id','dominant_reaction','reaction_ratio'],[[9,'sad',1],[1,'like',.8]],'User9all5sadratio1; user1fourlikeof5=.8; user2threeof6=.5fails.',('>= 0.60','>= 0.50'),'50% dominance does not satisfy60%.')])
add(325,'Unique department/employeeIDs, employee departmentreferencesvalid, names<=50chars. Same department names permitted; identity isdepartmentID.',[
 ('空部门与同名部门',{'departments':[(9,'Same'),(1,'Same'),(4,'Empty')],'employees':[(1,9,'A'),(2,9,'B'),(3,1,'C')]},['department_id','department_name','employee_count'],[[1,'Same',1],[4,'Empty',0],[9,'Same',2]],'Distinctsame-nameIDsretained; emptydepartmentcounts0not1; ascendingIDs1,4,9.',('COUNT(e.employee_id)','COUNT(*)'),'LEFTJOINplaceholder is not an employee.'),
 ('全部部门无雇员',{'departments':[(8,'A'),(2,'B')],'employees':[]},['department_id','department_name','employee_count'],[[2,'B',0],[8,'A',0]],'Tworealdepartmentrowswithzeroemployeesmustremain.',('LEFT JOIN','INNER JOIN'),'Empty departments must survive.')])
add(326,'Repeated loginrowsallowed; validnonNULLDATETIME. NoPKdeclared, datesmayrepeat.',[
 ('跨年与同日不同秒',{'user_logins':[(9,'2023-12-31 23:59:59'),(9,'2024-01-01 00:00:00'),(2,'2024-01-01 01:00:00'),(2,'2024-01-01 01:00:01')]},['user_id','last_login_at'],[[2,'2024-01-01 01:00:01'],[9,'2024-01-01 00:00:00']],'Choose latestfulltimestampnotminimumoronlydate; user2comesfirst.',('MAX(login_at)','MIN(login_at)'),'Most recent uses maximumtimestamp.'),
 ('重复登录与独立用户',{'user_logins':[(1,'2024-02-29 12:00:00'),(1,'2024-02-29 12:00:00'),(1,'2024-02-28 12:00:00'),(3,'2024-03-01 01:00:00')]},['user_id','last_login_at'],[[1,'2024-02-29 12:00:00'],[3,'2024-03-01 01:00:00']],'Duplicate latestlogin yieldsoneuserrow; eachuserhasownlatesttime.',('MAX(login_at)','MIN(login_at)'),'An earlier login cannot replace latest duplicate.')])
add(327,'Unique saleIDs, positiveorzero decimalamounts, validdates includingFeb29; groupyearandmonth, notmonthalone.',[
 ('同月不同年不可合并',{'monthly_sales':[(1,'2023-01-31',1.25),(2,'2024-01-01',2.75),(3,'2024-01-31',.5)]},['sale_month','total_amount'],[['2023-01',1.25],['2024-01',3.25]],'2023Jan1.25separatefrom2024Jan2.75+.5=3.25.',("'%Y-%m'","'%m'"),'Month number losesyearidentity.'),
 ('闰月月末与零金额月份',{'monthly_sales':[(1,'2024-02-28',.01),(2,'2024-02-29',.02),(3,'2024-04-01',0)]},['sale_month','total_amount'],[['2024-02',.03],['2024-04',0]],'Febtotal.03; Aprhasrealzerosaleandreturns0; Marchabsent.',('SUM(amount)','AVG(amount)'),'Amounts sum, not average.')])
add(328,'Uniquecustomer/orderIDs, valid customerreferences, product100istarget; customersmayhavenoorders.',[
 ('混合购买不能用不等于过滤',{'customers':[(1,'Both'),(2,'Other'),(3,'None')],'customer_orders':[(1,1,100),(2,1,101),(3,2,101)]},['customer_id','customer_name'],[[2,'Other'],[3,'None']],'Customer1bought100despitealso101excluded;2never100and3noordersincluded.',"SELECT DISTINCT c.customer_id,c.customer_name FROM customers c JOIN customer_orders o USING(customer_id) WHERE o.product_id<>100 ORDER BY c.customer_id",'Non-target order doesnot prove no target purchases.'),
 ('全部没有订单',{'customers':[(9,'A'),(1,'B')],'customer_orders':[]},['customer_id','customer_name'],[[1,'B'],[9,'A']],'Bothcustomersneverpurchased100qualify, sorted1then9.',('NOT EXISTS','EXISTS'),'Existence logic mustexclude buyers notnonbuyers.')])
add(329,'Unique student/coursepairs, scores0..100nonNULL; tiesreturnallstudents and percoursepartition.',[
 ('并列最高与跨课程',{'course_scores':[(9,10,100),(1,10,100),(2,10,99),(9,20,0),(1,20,1)]},['course_id','student_id','score'],[[10,1,100],[10,9,100],[20,1,1]],'Course10students1/9tie100bothretained;course20student1score1beats0.',('DENSE_RANK()','ROW_NUMBER()'),'ROW_NUMBER dropsonehighesttie.'),
 ('全零课程与单人课程',{'course_scores':[(2,5,0),(1,5,0),(9,7,80)]},['course_id','student_id','score'],[[5,1,0],[5,2,0],[7,9,80]],'Zeroistopscorewhenallzero;twopeersandsolecourse7studentallreturn.',('DENSE_RANK()','ROW_NUMBER()'),'Alltied studentsmustreturn evenzero.')])
add(330,'UniqueemployeeIDs, salarynonnegativeint, validdepartmentIDs, names<=50chars. Strictlyaboveownmean.',[
 ('等于均值排除与单人部门',{'salary_employees':[(1,10,'A',0),(2,10,'B',10),(3,10,'C',20),(4,20,'D',100)]},['employee_id','employee_name','department_id','salary'],[[3,'C',10,20]],'Dept10mean10onlysalary20above; salary10equalexcluded; soledept20salary100equalownmean.',('e.salary > a.avg_salary','e.salary >= a.avg_salary'),'Equalmeanemployeesarenotaboveaverage.'),
 ('部门平均不能用公司平均',{'salary_employees':[(1,10,'A',1),(2,10,'B',3),(3,20,'C',100),(4,20,'D',200)]},['employee_id','employee_name','department_id','salary'],[[2,'B',10,3],[4,'D',20,200]],'Dept10mean2includes3;dept20mean150includes200;companymean76wouldincorrectlyinclude100andexclude3.',"SELECT employee_id,employee_name,department_id,salary FROM salary_employees WHERE salary>(SELECT AVG(salary) FROM salary_employees) ORDER BY department_id,employee_id",'Globalaverage differsfrom departmentaverage.')])
add(331,'UniqueorderIDs, positive decimalamounts; validtimestamps. Timestamp tiesresolvedsmallestorderID, userIDsindependent.',[
 ('同刻不同编号择小',{'first_orders':[(9,1,'2024-01-01 00:00:00',90),(1,1,'2024-01-01 00:00:00',10),(2,2,'2024-01-02 00:00:00',20)]},['order_id','user_id','order_time','amount'],[[1,1,'2024-01-01 00:00:00',10],[2,2,'2024-01-02 00:00:00',20]],'User1sameearliesttimeIDs9/1choose1; user2soleorder2.',('ORDER BY order_time, order_id','ORDER BY order_time, order_id DESC'),'Same-time tie chooses smallestID.'),
 ('编号最小不是时间最早',{'first_orders':[(99,9,'2023-12-31 23:59:59',1),(1,9,'2024-01-01 00:00:00',2),(2,1,'2024-02-29 00:00:00',3)]},['order_id','user_id','order_time','amount'],[[2,1,'2024-02-29 00:00:00',3],[99,9,'2023-12-31 23:59:59',1]],'User9earliestID99notID1;outputuser1before9.',('ORDER BY order_time, order_id','ORDER BY order_id, order_time'),'TimeprecedestieID.')])
add(332,'UniquepaymentIDs, nonnegative decimalamounts and validnonNULLdates/userIDs. Sameuseramountdifferentdaynotduplicate.',[
 ('三维组合与二条端点',{'payments':[(1,1,'2024-01-01',10),(2,1,'2024-01-01',10),(3,1,'2024-01-02',10),(4,2,'2024-01-01',10),(5,2,'2024-01-01',11)]},['user_id','payment_date','amount','duplicate_count'],[[1,'2024-01-01',10,2]],'Onlyuser1Jan1amount10occurs2; otherdate,user,amountdonotjointhatcombination.',('COUNT(*) > 1','COUNT(*) > 2'),'Twoidenticalpaymentsalreadyduplicate.'),
 ('小数精度与三次计数',{'payments':[(1,9,'2024-02-29',.01),(2,9,'2024-02-29',.01),(3,9,'2024-02-29',.01),(4,9,'2024-02-29',.02),(5,1,'2024-02-29',.01),(6,1,'2024-02-29',.01)]},['user_id','payment_date','amount','duplicate_count'],[[1,'2024-02-29',.01,2],[9,'2024-02-29',.01,3]],'User1.01twice;user9.01thrice;.02distinctandnotreturned.',('COUNT(*) > 1','COUNT(*) > 2'),'Exactlytwo paymentsmustalsoappear.')])
add(333,'UniqueproductIDs, names<=50category<=30, nonnegative decimalprices. Allpricepeersreturnwithinowncategory.',[
 ('并列最高与零价格类别',{'category_products':[(9,'A','Book',10),(1,'B','Book',10),(3,'C','Book',9.99),(4,'D','Toy',0),(5,'E','Toy',0)]},['category','product_id','product_name','price'],[['Book',1,'B',10],['Book',9,'A',10],['Toy',4,'D',0],['Toy',5,'E',0]],'BookIDs1/9tie10;ToyIDs4/5tie0bothhighestwithinToy.',"WITH x AS(SELECT *,ROW_NUMBER()OVER(PARTITION BY category ORDER BY price DESC,product_id) r FROM category_products)SELECT category,product_id,product_name,price FROM x WHERE r=1 ORDER BY category,product_id",'One-rowrankingdropspricepeers.'),
 ('公司最高不能替代分类最高',{'category_products':[(1,'A','Book',.01),(2,'B','Book',.02),(3,'C','Toy',100)]},['category','product_id','product_name','price'],[['Book',2,'B',.02],['Toy',3,'C',100]],'Bookmax.02andToymax100eachreturn;globalmaxwouldloseBook.',('WHERE p2.category = p.category',''),'Maximum mustcorrelatecategory.')])

if __name__=='__main__':
    target=Path('outputs/testcases/designed-251-265.json')
    target.write_text(json.dumps(DESIGNS,ensure_ascii=False,indent=2)+'\n')
    print(f'{len(DESIGNS)} problems: {target}')
