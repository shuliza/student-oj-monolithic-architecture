#!/usr/bin/env python3
"""Problem-specific reviewed fixtures for IDs 40 through 57 (15 live IDs)."""
import json
import pathlib

from design_low_edge_cases import fixture


DESIGNS = {
 40: {
  'constraintsReview': 'Each followee/follower pair unique, no self follows. Cycles allowed; following multiple users must not multiply the count of ones own followers. Output sorted lexicographically by follower.',
  'cases': [
   ('多重关注、共同粉丝与字典序', 'Bob follows two users and has two followers, so join multiplication must not turn 2 into 4. Dan has one follower. Source rows are deliberately unordered; final Bob precedes Dan.', {'Follow': [('Dan','Zoe'),('Root','Bob'),('Other','Bob'),('Bob','Dan'),('Bob','Cal')]}, ['follower','num'], [['Bob',2],['Dan',1]], 'SELECT a.follower,COUNT(b.follower) AS num FROM Follow a JOIN Follow b ON a.follower=b.followee GROUP BY a.follower ORDER BY a.follower', 'Joining without DISTINCT counts each fan once for each account the target follows.'),
   ('环状关系与纯关注者纯被关注者', 'Amy and Ben follow each other and both qualify. Top is followed but follows nobody, and Leaf follows but is never followed, so neither appears.', {'Follow': [('Amy','Ben'),('Ben','Amy'),('Top','Leaf'),('Amy','Leaf')]}, ['follower','num'], [['Amy',2],['Ben',1]], 'SELECT followee AS follower,COUNT(*) AS num FROM Follow GROUP BY followee ORDER BY followee', 'Being followed alone is insufficient; user must also follow at least one account.') ]},
 41: {
  'constraintsReview': 'Unique salary IDs/employee IDs, employee foreign keys valid. At most one salary per employee per calendar month. Different employees can be paid on different dates of a month; compare by calendar month and department, not individual pay date.',
  'proposedAnswerSql': "WITH salaries AS (SELECT DATE_FORMAT(s.pay_date,'%Y-%m') AS pay_month,e.department_id,s.amount FROM Salary s JOIN Employee e USING(employee_id)), company AS (SELECT pay_month,AVG(amount) AS avg_amount FROM salaries GROUP BY pay_month), departments AS (SELECT pay_month,department_id,AVG(amount) AS avg_amount FROM salaries GROUP BY pay_month,department_id) SELECT d.pay_month,d.department_id,CASE WHEN d.avg_amount>c.avg_amount THEN 'higher' WHEN d.avg_amount<c.avg_amount THEN 'lower' ELSE 'same' END AS comparison FROM departments d JOIN company c USING(pay_month)",
  'answerCorrectionReason': 'Stored reference partitions by full pay_date despite requirement to compare monthly means. Employees can have different payday dates in the same month, causing conflicting comparison rows for a department.',
  'cases': [
   ('同月不同发薪日与不等人数', 'Jan department 1 salaries 100 and 0 average 50; department 2 salary 40 average 40; company employee-weighted mean 140/3=46.67. Correct statuses are higher/lower, with no extra same row for Jan 15.', {'Employee': [(1,1),(2,1),(3,2)], 'Salary': [(1,1,100,'2024-01-01'),(2,2,0,'2024-01-15'),(3,3,40,'2024-01-01')]}, ['pay_month','department_id','comparison'], [['2024-01',1,'higher'],['2024-01',2,'lower']], None, 'Original pay_date partition incorrectly treats each payday independently and yields an extra same department row.'),
   ('跨年度同月、零工资与没有发薪的部门', '2023 Jan company mean is (100+10+10)/3=40 => dept1 higher/dept2 lower; 2024 Jan all three salaries are 0 => same for both. Department 3 has no salary rows and is absent.', {'Employee': [(1,1),(2,2),(3,2),(4,3)], 'Salary': [(1,1,100,'2023-01-31'),(2,2,10,'2023-01-31'),(3,3,10,'2023-01-31'),(4,1,0,'2024-01-31'),(5,2,0,'2024-01-31'),(6,3,0,'2024-01-31')]}, ['pay_month','department_id','comparison'], [['2023-01',1,'higher'],['2023-01',2,'lower'],['2024-01',1,'same'],['2024-01',2,'same']], "SELECT DATE_FORMAT(s.pay_date,'%Y-%m') AS pay_month,e.department_id,'same' AS comparison FROM Salary s JOIN Employee e USING(employee_id) GROUP BY pay_month,e.department_id", 'A department comparison cannot always be same; unbalanced positive month must yield higher/lower.') ]},
 43: {
  'constraintsReview': 'No primary key; repeated integer values allowed. Use non-NULL signed INT values only. Missing singleton returns one NULL row.',
  'cases': [
   ('最大值重复、负数与零', '100 appears three times so is not single; -1 and 0 are single, making 0 the largest single value.', {'MyNumbers': [(100,),(0,),(-1,),(100,),(100,),(-5,),(-5,)]}, ['num'], [[0]], 'SELECT MAX(num) AS num FROM MyNumbers', 'Global maximum can be repeated; must filter singleton groups before choosing maximum.'),
   ('所有数字均重复', 'Two occurrences of 4 and three of -1 leave no singleton; MAX over empty singleton set must still yield one NULL row.', {'MyNumbers': [(4,),(4,),(-1,),(-1,),(-1,)]}, ['num'], [[None]], 'SELECT num FROM MyNumbers GROUP BY num HAVING COUNT(*)=1 ORDER BY num DESC LIMIT 1', 'LIMIT query produces zero rows instead of the required scalar NULL.') ]},
 45: {
  'constraintsReview': 'Seat IDs always contiguous beginning at 1, regardless of insertion order. Student names may repeat. Results ordered by resulting ID ascending.',
  'cases': [
   ('偶数六座与乱序插入', 'Every pair swaps, including final 5/6. Returned students by id are B,A,D,C,F,E; max ID must not be held fixed when even.', {'Seat': [(6,'F'),(2,'B'),(5,'E'),(1,'A'),(4,'D'),(3,'C')]}, ['id','student'], [[1,'B'],[2,'A'],[3,'D'],[4,'C'],[5,'F'],[6,'E']], 'SELECT id,student FROM Seat ORDER BY id', 'Leaving original seats unchanged fails every pair.'),
   ('唯一学生保持原座位', 'One odd final student has no swap partner and stays at ID 1, not 2 and not removed.', {'Seat': [(1,'Solo')]}, ['id','student'], [[1,'Solo']], 'SELECT CASE WHEN MOD(id,2)=1 THEN id+1 ELSE id-1 END AS id,student FROM Seat ORDER BY id', 'Blind odd/even ID arithmetic moves the unmatched final odd student out of range.') ]},
 47: {
  'constraintsReview': 'Product keys unique, every Customer.product_key references Product, customer_id non-NULL. Customer rows can duplicate. Keep Product nonempty to avoid unspecified empty-catalog vacuous semantics.',
  'cases': [
   ('重复购买不能替代不同产品', 'Customer 1 buys all 3 products with duplicates, customer 2 buys only product 10 three times, and customer 3 buys two distinct products. Only customer 1 qualifies.', {'Product': [(10,),(20,),(30,)], 'Customer': [(1,10),(1,10),(1,20),(1,30),(2,10),(2,10),(2,10),(3,10),(3,20)]}, ['customer_id'], [[1]], 'SELECT customer_id FROM Customer GROUP BY customer_id HAVING COUNT(*)=(SELECT COUNT(*) FROM Product)', 'COUNT(*) mistakes three repeated purchases for complete coverage and rejects extra purchases by true complete customer.'),
   ('单产品目录与多次购买', 'With exactly one catalog product, both customer 7 buying twice and 9 buying once have complete coverage.', {'Product': [(80,)], 'Customer': [(7,80),(7,80),(9,80)]}, ['customer_id'], [[7],[9]], 'SELECT customer_id FROM Customer GROUP BY customer_id HAVING COUNT(*)=(SELECT COUNT(*) FROM Product)', 'Repeated purchases must not disqualify a customer who owns every catalog product.') ]},
 48: {
  'constraintsReview': 'timestamp unique; actor/director pair can repeat across distinct timestamps. No requirement that timestamp be contiguous. Must group by BOTH IDs, threshold inclusive 3.',
  'cases': [
   ('恰好三次、超过三次与差一次', 'Pair (1,10) has exactly 3, (2,20) has 4, and (1,20) has 2. Both first pairs qualify once.', {'ActorDirector': [(1,10,10),(1,10,20),(1,10,30),(2,20,40),(2,20,50),(2,20,60),(2,20,70),(1,20,80),(1,20,90)]}, ['actor_id','director_id'], [[1,10],[2,20]], 'SELECT actor_id,director_id FROM ActorDirector GROUP BY actor_id,director_id HAVING COUNT(*)=3', 'Exactly-three predicate loses pairs collaborating more than three times.'),
   ('单侧累计超过三次但每对不足', 'Actor 1 collaborates with each of two directors twice; director 10 collaborates with each of two actors twice. No individual pair reaches 3.', {'ActorDirector': [(1,10,1),(1,10,2),(1,20,3),(1,20,4),(2,10,5),(2,10,6)]}, ['actor_id','director_id'], [], 'SELECT actor_id,director_id FROM ActorDirector GROUP BY actor_id HAVING COUNT(*)>=3', 'Grouping by actor alone combines different directors into false qualifying pairs.') ]},
 49: {
  'constraintsReview': 'Unique (sale_id,year), valid product foreign keys, product names fit VARCHAR(10). Same displayed product name permitted. Every sale row preserved; unsold products excluded.',
  'cases': [
   ('相同输出行保留与单价不是总额', 'Two independent sales have identical output Shared/2024/7 and must remain duplicate rows, despite differing quantities. Product 20 shares name and contributes price 9.', {'Product': [(10,'Shared'),(20,'Shared'),(30,'Unsold')], 'Sales': [(1,10,2024,2,7),(2,10,2024,3,7),(3,20,2024,1,9)]}, ['product_name','year','price'], [['Shared',2024,7],['Shared',2024,7],['Shared',2024,9]], 'SELECT DISTINCT p.product_name,s.year,s.price FROM Sales s JOIN Product p USING(product_id)', 'DISTINCT incorrectly removes separate sales with identical projected values.'),
   ('同销售编号跨年复用与未售产品', 'sale_id 99 is valid in both 2023 and 2024, each with a different price. Return both per-unit prices and no row for unsold product.', {'Product': [(1,'Sold'),(2,'Unsold')], 'Sales': [(99,1,2024,10,100),(99,1,2023,5,80)]}, ['product_name','year','price'], [['Sold',2024,100],['Sold',2023,80]], 'SELECT p.product_name,s.year,s.price*s.quantity AS price FROM Sales s JOIN Product p USING(product_id)', 'Output asks unit price, not revenue quantity times price.') ]},
 50: {
  'constraintsReview': 'sale_id alone is unique for this problem, valid product foreign keys, product names at most 10 characters. Sum quantities across every year; exclude catalog products with no sales as in official example.',
  'cases': [
   ('重复数量、同名产品与多个年份', 'Product 1 quantities 5+5+1 total 11; product 2 quantity 7 total 7 even though both names are Same; unsold product 3 excluded.', {'Product': [(1,'Same'),(2,'Same'),(3,'Unsold')], 'Sales': [(1,1,2022,5,100),(2,1,2023,5,200),(3,1,2024,1,300),(4,2,2024,7,100)]}, ['product_id','total_quantity'], [[1,11],[2,7]], 'SELECT product_id,SUM(DISTINCT quantity) AS total_quantity FROM Sales GROUP BY product_id', 'Repeated quantity values correspond to separate sales and must all count.'),
   ('单产品跨年销售与零数量', 'Product 9 has quantities 0,10,20 => 30; sale IDs 1,2,3 are distinct across years. Product 8 is unsold and absent.', {'Product': [(9,'Sold'),(8,'Unsold')], 'Sales': [(1,9,2020,0,100),(2,9,2021,10,100),(3,9,2021,20,100)]}, ['product_id','total_quantity'], [[9,30]], 'SELECT product_id,COUNT(*) AS total_quantity FROM Sales GROUP BY product_id', 'Number of sale rows is not total sold quantity.') ]},
 51: {
  'constraintsReview': 'Unique (sale_id,year); a product may have multiple entries in its first year. Every first-year sale must return separately, including identical projected values.',
  'cases': [
   ('第一年多条销售且不是最低价格年', 'Product 1 has two 2020 rows qty2/price100 and qty3/price200, plus cheaper 2021 row excluded. Product 2 earliest 2019 independent of product 1.', {'Sales': [(9,1,2021,8,50),(1,1,2020,2,100),(2,1,2020,3,200),(1,2,2019,4,300),(2,2,2022,5,100)]}, ['product_id','first_year','quantity','price'], [[1,2020,2,100],[1,2020,3,200],[2,2019,4,300]], 'SELECT product_id,year AS first_year,quantity,price FROM (SELECT *,ROW_NUMBER() OVER(PARTITION BY product_id ORDER BY year) AS rn FROM Sales) s WHERE rn=1', 'ROW_NUMBER=1 loses other legitimate sales from the same earliest year.'),
   ('全部首年且输出重复记录', 'Product 7 has two distinct sale IDs but identical year/quantity/price. Both rows remain; product 8 one row also remains.', {'Sales': [(1,7,2024,1,9),(2,7,2024,1,9),(3,8,2024,2,8)]}, ['product_id','first_year','quantity','price'], [[7,2024,1,9],[7,2024,1,9],[8,2024,2,8]], 'SELECT DISTINCT product_id,year AS first_year,quantity,price FROM Sales', 'DISTINCT erases separate first-year sale entries.') ]},
 52: {
  'constraintsReview': 'Unique project/employee pairs and employee IDs; all references valid. Experience non-NULL and nonnegative; names fit VARCHAR(10). Same employee may work on multiple projects.',
  'cases': [
   ('三分之一小数、零经验与员工重用', 'Project 10 experiences 0,0,1 average 1/3 => 0.33; project 20 has 1 and 4 => 2.50. Employee 3 participates in both without causing multiplication.', {'Employee': [(1,'A',0),(2,'B',0),(3,'C',1),(4,'D',4)], 'Project': [(10,1),(10,2),(10,3),(20,3),(20,4)]}, ['project_id','average_years'], [[10,0.33],[20,2.50]], 'SELECT p.project_id,AVG(e.experience_years) AS average_years FROM Project p JOIN Employee e USING(employee_id) GROUP BY p.project_id', 'Unrounded recurring average does not meet two-decimal requirement.'),
   ('单人零经验与重复经验值', 'Project 1 singleton zero => 0; project 2 experiences 2,2,5 => 3.00. DISTINCT average wrongly weights equal-experience employees only once.', {'Employee': [(1,'A',0),(2,'B',2),(3,'C',2),(4,'D',5),(5,'Unused',99)], 'Project': [(1,1),(2,2),(2,3),(2,4)]}, ['project_id','average_years'], [[1,0],[2,3]], 'SELECT p.project_id,ROUND(AVG(DISTINCT e.experience_years),2) AS average_years FROM Project p JOIN Employee e USING(employee_id) GROUP BY p.project_id', 'Average is per employee, so distinct experience values must not be deduplicated.') ]},
 53: {
  'constraintsReview': 'Project/employee pairs unique and all referenced employees exist; project sizes count members, not experience or global headcount. Tied maximum projects all qualify.',
  'cases': [
   ('两个并列最大项目与共同成员', 'Projects 10 and 30 each have two members; project 20 has one. Shared employee 1 belongs to both maximum projects without reducing either count.', {'Employee': [(1,'A',0),(2,'B',1),(3,'C',2)], 'Project': [(30,1),(10,1),(20,2),(30,3),(10,2)]}, ['project_id'], [[10],[30]], 'SELECT project_id FROM Project GROUP BY project_id ORDER BY COUNT(*) DESC LIMIT 1', 'LIMIT 1 discards other tied maximum projects.'),
   ('所有项目各一人', 'All three single-member projects tie for maximum size one and must all return, even when two projects share the same employee.', {'Employee': [(1,'A',10),(2,'B',20)], 'Project': [(9,1),(2,1),(7,2)]}, ['project_id'], [[9],[2],[7]], 'SELECT project_id FROM Project GROUP BY project_id HAVING COUNT(*)>1', 'Maximum project need not have more than one employee.') ]},
 54: {
  'constraintsReview': 'Unique project/employee pairs and employees; foreign keys valid. Use nonnegative non-NULL experience; tied experience allowed and all top employees must appear per project.',
  'cases': [
   ('每项目独立并列最大值', 'Project 10 has employees 1/2 tied at experience 10; project 20 members 3/4 top at 5 despite global maximum 10; singleton project 30 employee 5 at 0 qualifies.', {'Employee': [(1,'A',10),(2,'B',10),(3,'C',5),(4,'D',1),(5,'E',0)], 'Project': [(10,1),(10,2),(20,3),(20,4),(30,5)]}, ['project_id','employee_id'], [[10,1],[10,2],[20,3],[30,5]], 'SELECT p.project_id,p.employee_id FROM Project p JOIN Employee e USING(employee_id) WHERE e.experience_years=(SELECT MAX(experience_years) FROM Employee)', 'Project top experience is local, not company-wide.'),
   ('全零并列与多项目同一员工', 'Project 1 has two tied zero-year employees so both qualify; project 2 has employee 2 and unused high-experience employee 3 does not influence results.', {'Employee': [(1,'A',0),(2,'B',0),(3,'Unused',99)], 'Project': [(1,1),(1,2),(2,2)]}, ['project_id','employee_id'], [[1,1],[1,2],[2,2]], 'SELECT project_id,employee_id FROM (SELECT p.*,ROW_NUMBER() OVER(PARTITION BY project_id ORDER BY experience_years DESC) rn FROM Project p JOIN Employee e USING(employee_id)) x WHERE rn=1', 'ROW_NUMBER=1 suppresses tied most-experienced project members.') ]},
 55: {
  'constraintsReview': 'Product IDs unique and sales foreign keys valid. Sales can duplicate. Prices are total sale amounts, not per-unit prices; choose sales consistent with quantity times listed unit price to avoid ambiguity.',
  'cases': [
   ('重复销售、累计额和并列最高', 'Seller 1 has two identical sales amount100 each =>200; seller 2 single amount200 =>200; seller 3 amount150 =>150. Both 1/2 qualify, duplication must count.', {'Product': [(1,'P',50)], 'Sales': [(1,1,1,'2024-01-01',2,100),(1,1,1,'2024-01-01',2,100),(2,1,2,'2024-01-02',4,200),(3,1,3,'2024-01-03',3,150)]}, ['seller_id'], [[1],[2]], 'SELECT seller_id FROM Sales GROUP BY seller_id HAVING SUM(DISTINCT price)=(SELECT MAX(t) FROM (SELECT SUM(DISTINCT price) t FROM Sales GROUP BY seller_id) q)', 'Duplicate sale rows are distinct contributions; SUM(DISTINCT price) undercounts seller 1.'),
   ('总额不再乘数量、单笔最大不等于累计最大', 'Seller 1 sells qty3 amount300; seller 2 has two qty2 amount200 each =>400 and wins. Multiplying total price by quantity yields 900 vs800, wrongly choosing seller1.', {'Product': [(1,'P',100)], 'Sales': [(1,1,1,'2024-01-01',3,300),(2,1,2,'2024-01-02',2,200),(2,1,3,'2024-01-03',2,200)]}, ['seller_id'], [[2]], 'SELECT seller_id FROM Sales GROUP BY seller_id ORDER BY SUM(price*quantity) DESC LIMIT 1', 'Sales.price already includes quantity; multiplying again changes the winner.') ]},
 56: {
  'constraintsReview': 'Product IDs unique, Sales product foreign keys valid, buyer_id and sale_date non-NULL. S8/iPhone each represented by named product; IDs deliberately not 1/3. Duplicate Sales allowed.',
  'cases': [
   ('产品ID改变、重复购买与双手机排除', 'Buyer 1 buys S8 twice and G4 once but no iPhone => returned once. Buyer2 buys both S8 and iPhone =>excluded; buyer3 only G4 excluded. Match by names, not assumed product IDs.', {'Product': [(20,'S8',100),(30,'iPhone',200),(40,'G4',50)], 'Sales': [(1,20,1,'2024-01-01',1,100),(1,20,1,'2024-01-01',1,100),(2,40,1,'2024-01-02',1,50),(1,20,2,'2024-01-01',1,100),(2,30,2,'2024-01-02',1,200),(3,40,3,'2024-01-03',1,50)]}, ['buyer_id'], [[1]], "SELECT DISTINCT s.buyer_id FROM Sales s JOIN Product p USING(product_id) WHERE p.product_name='S8'", 'Having an S8 purchase alone is insufficient if buyer also bought iPhone.'),
   ('所有S8买家也买iPhone且其他买家不符', 'Buyer7 buys iPhone first then S8, so order of purchases does not matter and no result is returned. Buyer8 only iPhone, buyer9 only G4 do not qualify either.', {'Product': [(20,'S8',100),(30,'iPhone',200),(40,'G4',50)], 'Sales': [(1,30,7,'2024-01-01',1,200),(2,20,7,'2024-01-02',1,100),(3,30,8,'2024-01-03',1,200),(4,40,9,'2024-01-04',1,50)]}, ['buyer_id'], [], "SELECT DISTINCT s.buyer_id FROM Sales s JOIN Product p USING(product_id) WHERE p.product_name<>'iPhone'", 'A non-iPhone row is not evidence that the buyer never bought iPhone or that S8 was bought.') ]},
 57: {
  'constraintsReview': 'Product IDs unique, valid Sales foreign keys. Valid non-NULL sale dates, duplicate sales permitted. Product must have at least one sale, and every sale must be within inclusive 2019-01-01..2019-03-31.',
  'cases': [
   ('日期双端点、范围前后与未售产品', 'Product1 sold at both exact endpoints qualifies. Product2 sold Jan2 and previous Dec31 excluded; product3 sold Mar31 and Apr1 excluded; product4 has no sales and excluded.', {'Product': [(1,'Edges',100),(2,'Before',100),(3,'After',100),(4,'Unsold',100)], 'Sales': [(1,1,1,'2019-01-01',1,100),(1,1,2,'2019-03-31',1,100),(2,2,3,'2018-12-31',1,100),(2,2,4,'2019-01-02',1,100),(3,3,5,'2019-03-31',1,100),(3,3,6,'2019-04-01',1,100)]}, ['product_id','product_name'], [[1,'Edges']], "SELECT DISTINCT p.product_id,p.product_name FROM Product p JOIN Sales s USING(product_id) WHERE s.sale_date BETWEEN '2019-01-01' AND '2019-03-31'", 'Filtering rows in range cannot detect that a product also sold outside range.'),
   ('重复合格销售与其他年份相同月日', 'Product7 has repeated Jan1 sales and qualifies once. Product8 sold only Jan1 in 2020 and product9 only Dec31 2018 are excluded despite resembling boundary dates.', {'Product': [(7,'In',100),(8,'NextYear',100),(9,'PrevYear',100)], 'Sales': [(1,7,1,'2019-01-01',1,100),(1,7,1,'2019-01-01',1,100),(2,8,2,'2020-01-01',1,100),(3,9,3,'2018-12-31',1,100)]}, ['product_id','product_name'], [[7,'In']], 'SELECT p.product_id,p.product_name FROM Product p JOIN Sales s USING(product_id) GROUP BY p.product_id,p.product_name HAVING MAX(MONTH(s.sale_date))<=3', 'Month-only filtering ignores required year and incorrectly includes next-year January sales.') ]},
}


def main():
    source = {p['id']: p for p in json.loads(pathlib.Path('staging/three-case-problems.json').read_text(encoding='utf8'))['problems']}
    output = []
    for problem_id, design in DESIGNS.items():
        problem = source[problem_id]
        entry = {'problemId': problem_id, 'title': problem['title'], 'constraintsReview': design['constraintsReview'], 'cases': []}
        for key in ('proposedAnswerSql','answerCorrectionReason'):
            if key in design:
                entry[key] = design[key]
        for ordinal, (label, rationale, tables, columns, rows, wrong_sql, why_wrong) in enumerate(design['cases'], 2):
            if wrong_sql is None:
                wrong_sql = problem['answer_sql']
            entry['cases'].append({'ordinal': ordinal, 'label': label, 'rationale': rationale,
                                   'initSql': fixture(problem, tables), 'expectedColumns': columns, 'expectedRows': rows,
                                   'expectedDerivation': rationale, 'wrongSql': wrong_sql, 'whyWrong': why_wrong})
        output.append(entry)
    destination = pathlib.Path('outputs/testcases/designed-third.json')
    destination.parent.mkdir(parents=True, exist_ok=True)
    destination.write_text(json.dumps(output, ensure_ascii=False, indent=2)+'\n', encoding='utf8')
    print(f'Designed {len(output)} problems / {sum(len(p["cases"]) for p in output)} edge datasets: {destination}')


if __name__ == '__main__':
    main()
