#!/usr/bin/env python3
"""Explicit, individually reviewed edge fixtures for the first 15 live exercises.

Expected outputs below are hand derived from problem requirements; the validator
compares these independent expectations against the stored reference answer.
"""
import json
import pathlib
import re


def quote(value):
    if value is None:
        return 'NULL'
    if isinstance(value, (int, float)):
        return str(value)
    return "'" + value.replace('\\', '\\\\').replace("'", "''") + "'"


def fixture(problem, tables):
    creates = re.findall(r'CREATE\s+TABLE\s+(?:IF\s+NOT\s+EXISTS\s+)?[^;]+;', problem['init_sql'], re.I)
    if len(creates) != len(tables):
        raise ValueError(f"Schema/table count mismatch for {problem['id']}")
    sql = creates[:]
    for table, rows in tables.items():
        if rows:
            sql.append(f'INSERT INTO `{table}` VALUES ' + ','.join('('+','.join(quote(v) for v in row)+')' for row in rows)+';')
    return '\n'.join(sql)


DESIGNS = {
 1: {
  'constraintsReview': 'PersonId and AddressId are unique. Address.personId is not unique; orphan Address rows exist in the official basic example. Missing addresses yield SQL NULL; duplicate projected names must survive.',
  'cases': [
   ('多个地址、孤立地址与同名人员', 'Person 10 has two addresses, 20 is unaddressed, 30 shares the same displayed name as 20. A left join must keep all persons and both addresses, without DISTINCT collapsing the two NULL rows.',
    {'Person': [(30,'Mei','Chen'),(10,'Bo','Li'),(20,'Mei','Chen')], 'Address': [(101,10,'Shanghai','Shanghai'),(102,10,'Suzhou','Jiangsu'),(103,99,'Orphan','Elsewhere')]}, ['firstName','lastName','city','state'], [['Mei','Chen',None,None],['Bo','Li','Shanghai','Shanghai'],['Bo','Li','Suzhou','Jiangsu'],['Mei','Chen',None,None]]),
   ('完全没有地址记录', 'An empty Address relation must preserve every Person as a NULL-extended output row; inner joins fail.',
    {'Person': [(7,'A','One'),(400,'B','Two')], 'Address': []}, ['firstName','lastName','city','state'], [['A','One',None,None],['B','Two',None,None]])]},
 3: {
  'constraintsReview': 'IDs unique, salary is INT. No extra positivity or nonempty restriction is stated. Use nonnegative values including 0 and signed INT maximum; never duplicate IDs.',
  'cases': [
   ('最高薪水重复与整数上限', 'Two equal maximum salaries count as one distinct salary; second distinct salary is 200, not another maximum.', {'Employee': [(5,2147483647),(1,200),(8,2147483647),(9,0)]}, ['second_highest_salary'], [[200]]),
   ('只有一种薪水', 'No second distinct salary exists even though three employees exist; output must be one row containing NULL, not an empty relation.', {'Employee': [(10,500),(20,500),(30,500)]}, ['second_highest_salary'], [[None]])]},
 4: {
  'constraintsReview': 'Unique score IDs; values have two fractional digits within DECIMAL(3,2). No ties may be discarded; scores must descend and rank gaps are forbidden.',
  'cases': [
   ('多层并列与连续名次', 'Three maximum scores occupy rank 1, both middle scores rank 2, and one minimum rank 3. RANK and ROW_NUMBER are both wrong.', {'Scores': [(9,2.50),(1,9.99),(4,5.01),(3,9.99),(6,5.01),(2,9.99)]}, ['score','rank'], [['9.99',1],['9.99',1],['9.99',1],['5.01',2],['5.01',2],['2.50',3]]),
   ('零分、百分位差异与重复最低分', '0.01 and 0.00 must be distinct ranks; both zero scores remain rank 2. Integer casts incorrectly collapse scores.', {'Scores': [(20,0.00),(5,0.01),(10,0.00)]}, ['score','rank'], [['0.01',1],['0.00',2],['0.00',2]])]},
 6: {
  'constraintsReview': 'Employee IDs unique; manager IDs point to existing rows or are NULL. Salaries nonnegative INT. Names need not be unique. Manager chains are acyclic.',
  'cases': [
   ('经理链、同名员工和相等工资', 'Two distinct employees named Same exceed their immediate manager; the manager also exceeds its manager. An equal-paid employee is excluded. Deduplicating names is wrong.', {'Employee': [(90,'Boss',100,None),(5,'Lead',200,90),(8,'Same',201,5),(9,'Same',250,5),(1,'Equal',200,5)]}, ['Employee'], [['Lead'],['Same'],['Same']]),
   ('没有员工高于经理', 'Equal pay is not greater pay, lower pay is excluded, and highest-paid independent employee without a manager cannot qualify.', {'Employee': [(100,'Root',1000,None),(1,'Equal',1000,100),(2,'Lower',999,100),(3,'Independent',2000,None)]}, ['Employee'], [])]},
 7: {
  'constraintsReview': 'IDs unique. All email values non-NULL and lowercase as explicitly required. A duplicate email appears once in output regardless of its occurrence count.',
  'cases': [
   ('三个重复与多个重复分组', 'An email repeated three times and one repeated twice should each appear once. COUNT=2 loses the triple group; a self-join without DISTINCT repeats it.', {'Person': [(1,'triple@a.com'),(2,'double@a.com'),(3,'triple@a.com'),(4,'single@a.com'),(5,'double@a.com'),(6,'triple@a.com')]}, ['email'], [['triple@a.com'],['double@a.com']]),
   ('没有重复邮箱', 'Three lowercase distinct emails, including similar-looking addresses, produce an empty result.', {'Person': [(9,'a@b.com'),(4,'aa@b.com'),(1,'a@bb.com')]}, ['email'], [])]},
 8: {
  'constraintsReview': 'Customer and order IDs unique. Every Orders.customerId references an existing customer; no NULL foreign keys invented. Names need not be unique.',
  'cases': [
   ('完全没有订单', 'All three customers are returned when Orders is empty, including two distinct customers with the same name.', {'Customers': [(1,'Same'),(20,'Same'),(30,'Other')], 'Orders': []}, ['Customers'], [['Same'],['Same'],['Other']]),
   ('多次订购与同名未订购客户', 'Only two unordering customers named Same qualify. Five orders for another customer must not multiply or suppress unrelated customer rows.', {'Customers': [(7,'Buyer'),(20,'Same'),(30,'Same'),(99,'Ordered')], 'Orders': [(1,7),(2,7),(3,7),(4,7),(5,7),(8,99)]}, ['Customers'], [['Same'],['Same']])]},
 9: {
  'constraintsReview': 'Unique employee/department IDs; all employee department IDs valid. Names not required unique; salary nonnegative. Department grouping must use its ID, not its displayed name.',
  'cases': [
   ('同名部门各自最高与并列最高', 'Two departments called Shared have maxima 100 and 500 independently. Both tied employees in first department remain, and lower salaries disappear.', {'Department': [(1,'Shared'),(2,'Shared'),(3,'Empty')], 'Employee': [(1,'Alpha',100,1),(2,'Beta',100,1),(3,'Low',99,1),(4,'Gamma',500,2),(5,'Delta',400,2)]}, ['Department','Employee','Salary'], [['Shared','Alpha',100],['Shared','Beta',100],['Shared','Gamma',500]]),
   ('单人部门、零薪水与空部门', 'A department with one zero-paid employee still has a highest salary; empty departments produce no employee rows.', {'Department': [(1,'Zero'),(2,'Solo'),(3,'Vacant')], 'Employee': [(99,'Zed',0,1),(10,'Ari',2147483647,2)]}, ['Department','Employee','Salary'], [['Zero','Zed',0],['Solo','Ari',2147483647]])]},
 10: {
  'constraintsReview': 'All IDs unique and department foreign keys valid. No two employees have identical name/salary/department triples. Ties allowed with distinct employee names.',
  'cases': [
   ('前三种薪水包含大量并列', 'Three employees tied at 900 do not consume all three distinct-salary slots; 800 and both 700 employees qualify, while 600 does not.', {'Department': [(1,'Dense')], 'Employee': [(1,'A',900,1),(2,'B',900,1),(3,'C',900,1),(4,'D',800,1),(5,'E',700,1),(6,'F',700,1),(7,'G',600,1)]}, ['Department','Employee','Salary'], [['Dense','A',900],['Dense','B',900],['Dense','C',900],['Dense','D',800],['Dense','E',700],['Dense','F',700]]),
   ('同名部门、小部门与第四薪资', 'Independent same-name departments cannot share ranking. Every employee in a two-salary department qualifies, while salary 0 in a four-salary department is excluded.', {'Department': [(1,'Shared'),(2,'Shared'),(3,'Empty')], 'Employee': [(1,'A',10,1),(2,'B',5,1),(3,'C',1000,2),(4,'D',100,2),(5,'E',10,2),(6,'F',0,2)]}, ['Department','Employee','Salary'], [['Shared','A',10],['Shared','B',5],['Shared','C',1000],['Shared','D',100],['Shared','E',10]])]},
 12: {
  'constraintsReview': 'ID and recordDate unique. Valid DATE values, signed integer temperatures. Missing days permitted; yesterday means calendar yesterday, not prior recorded row or prior ID.',
  'cases': [
   ('乱序ID、闰日、跨月与日期空洞', '2020-02-29 is warmer than Feb 28; Mar 1 is warmer than leap day. Mar 3 lacks Mar 2 and cannot qualify despite warming over prior row.', {'Weather': [(8,'2020-03-03',20),(90,'2020-02-28',-5),(2,'2020-03-01',0),(7,'2020-02-29',-1)]}, ['id'], [[7],[2]]),
   ('跨年、相等温度与负温度', 'Jan 1 rises from -20 to -19 across year boundary; Jan 2 equals Jan 1 and Jan 3 falls, so only id 1 qualifies.', {'Weather': [(40,'2023-12-31',-20),(1,'2024-01-01',-19),(15,'2024-01-02',-19),(3,'2024-01-03',-30)]}, ['id'], [[1]])]},
 13: {
  'constraintsReview': 'Trips/Users IDs unique; both trip user IDs exist with client/driver roles. Enum values valid and dates ISO strings. Both parties must be unbanned; inclusive fixed date range.',
  'cases': [
   ('日期端点、禁用司机和四舍五入', 'Oct 1 has one cancel of three eligible trips => 0.33; Oct 3 has two cancels of three => 0.67. Banned-driver/client trips and dates immediately outside range are ignored.', {'Users': [(1,'No','client'),(2,'Yes','client'),(10,'No','driver'),(11,'Yes','driver')], 'Trips': [(1,1,10,1,'completed','2013-09-30'),(2,1,10,1,'cancelled_by_client','2013-10-01'),(3,1,10,1,'completed','2013-10-01'),(4,1,10,1,'completed','2013-10-01'),(5,1,11,1,'cancelled_by_driver','2013-10-01'),(6,2,10,1,'completed','2013-10-01'),(7,1,10,1,'cancelled_by_driver','2013-10-03'),(8,1,10,1,'cancelled_by_client','2013-10-03'),(9,1,10,1,'completed','2013-10-03'),(10,1,10,1,'completed','2013-10-04')]}, ['Day','Cancellation Rate'], [['2013-10-01','0.33'],['2013-10-03','0.67']]),
   ('全取消、全完成和只有禁用行程的一天', 'Oct 1 eligible trips both cancel => 1.00; Oct 2 has no eligible trips so no row; Oct 3 only completes => 0.00.', {'Users': [(1,'No','client'),(2,'Yes','client'),(10,'No','driver'),(11,'Yes','driver')], 'Trips': [(1,1,10,1,'cancelled_by_client','2013-10-01'),(2,1,10,1,'cancelled_by_driver','2013-10-01'),(3,2,10,1,'cancelled_by_client','2013-10-02'),(4,1,11,1,'completed','2013-10-02'),(5,1,10,1,'completed','2013-10-03')]}, ['Day','Cancellation Rate'], [['2013-10-01','1.00'],['2013-10-03','0.00']])]},
 14: {
  'constraintsReview': 'Each (player_id,event_date) unique. Nonnegative games and valid dates. A zero-game login counts. Players can share dates and devices.',
  'cases': [
   ('插入顺序反转与零游戏首次登录', 'The earliest date is Dec 31 even though Jan 2 is inserted first and games_played is 0 at first login. A different player has a still earlier login.', {'Activity': [(1,10,'2024-01-02',5),(2,20,'2023-01-01',1),(1,30,'2023-12-31',0),(2,40,'2024-01-01',4)]}, ['player_id','first_login'], [[1,'2023-12-31'],[2,'2023-01-01']]),
   ('各玩家独立最小值与跨闰日', 'Players 5 and 99 share Feb 29 but have different first-login dates. A single-row player retains its sole date.', {'Activity': [(99,1,'2024-02-29',0),(5,1,'2024-03-01',3),(5,2,'2024-02-29',2),(99,3,'2024-02-28',1),(8,4,'2024-03-01',0)]}, ['player_id','first_login'], [[5,'2024-02-29'],[99,'2024-02-28'],[8,'2024-03-01']])]},
 15: {
  'constraintsReview': 'Unique player/date pairs, valid dates, nonnegative games. Device identifier is not date-ordered; multiple players can share a device.',
  'cases': [
   ('首日设备不是最小设备且零游戏', 'Player 1 first logs in on device 99 then device 1; player 2 first logs in on device 50 then device 2. MIN(device_id) and arbitrary grouped device fail.', {'Activity': [(1,1,'2024-01-02',3),(2,2,'2024-03-02',2),(1,99,'2024-01-01',0),(2,50,'2024-03-01',0)]}, ['player_id','device_id'], [[1,99],[2,50]]),
   ('共享设备、日期间隔与单次登录', 'A shared device cannot merge players. Player 10 returns on same device then switches, but only initial device 7 is returned once.', {'Activity': [(10,7,'2020-02-28',0),(10,7,'2020-03-01',5),(10,8,'2020-06-01',1),(20,7,'2020-03-01',1),(30,99,'2020-02-29',0)]}, ['player_id','device_id'], [[10,7],[20,7],[30,99]])]},
 16: {
  'constraintsReview': 'Unique player/date pairs, valid dates, nonnegative games. Cumulative total includes the current event and resets for each player. Every login date must return a row, including zero-game dates.',
  'cases': [
   ('乱序日志、零游戏和玩家分区', 'Player 1 totals 4,4,11 chronologically; player 2 totals 1,3 independently. Omitting current date, aggregating total games per player, or filtering zero games fails.', {'Activity': [(1,1,'2024-03-03',7),(2,1,'2024-03-01',1),(1,2,'2024-03-01',4),(1,2,'2024-03-02',0),(2,1,'2024-03-03',2)]}, ['player_id','event_date','games_played_so_far'], [[1,'2024-03-01',4],[1,'2024-03-02',4],[1,'2024-03-03',11],[2,'2024-03-01',1],[2,'2024-03-03',3]]),
   ('日期大间隔、单人零累计与设备切换', 'Only actual login dates appear; cumulative games are 0,100000,200000 despite years between events and changing devices. Another player remains 0.', {'Activity': [(9,10,'2020-02-29',0),(9,20,'2023-12-31',100000),(9,30,'2024-01-01',100000),(3,30,'2024-01-01',0)]}, ['player_id','event_date','games_played_so_far'], [[3,'2024-01-01',0],[9,'2020-02-29',0],[9,'2023-12-31',100000],[9,'2024-01-01',200000]])]},
 17: {
  'constraintsReview': 'Unique player/date pairs; nonempty player population avoids unspecified 0/0 semantics. Games can be 0; retention counts login regardless of device/game count. Round ratio to two decimals.',
  'cases': [
   ('跨年与闰日次日、玩家去重分母', 'Players 1 and 2 return on the calendar day after first login across year/leap boundaries; player 3 does not. Many extra activity rows must not affect denominator 3, so fraction is 0.67.', {'Activity': [(1,1,'2023-12-31',0),(1,2,'2024-01-01',0),(1,2,'2024-01-02',1),(2,3,'2024-02-28',0),(2,4,'2024-02-29',1),(2,4,'2024-03-01',2),(3,5,'2024-01-01',1),(3,5,'2024-01-03',2)]}, ['fraction'], [['0.67']]),
   ('后续连续登录不算首次次日留存', 'Player 1 first logs in Jan 1 then Jan 3/4; this later consecutive pair is irrelevant. Player 2 only logs in once; no player returns on first-login next day => 0.00.', {'Activity': [(1,1,'2024-01-01',1),(1,1,'2024-01-03',2),(1,1,'2024-01-04',3),(2,2,'2024-02-01',0)]}, ['fraction'], [['0.00']])]},
 18: {
  'constraintsReview': 'Unique employee IDs, nonnegative salaries. Current description omits salary-tie ordering; stored answer orders by salary only. These fixtures ensure selected median IDs are unambiguous even with ties: no tie crosses a selection boundary. A deterministic ID tie rule should be added before stronger boundary-tie tests.',
  'cases': [
   ('单人、双人、奇数与偶数组', 'Company A singleton outputs id 90; B two-person outputs both 10/11; C three salaries selects 22; D four salaries selects middle ids 31/32. Return employee rows rather than average salary.', {'Employee': [(90,'A',10),(11,'B',200),(10,'B',100),(23,'C',300),(21,'C',100),(22,'C',200),(33,'D',40),(30,'D',10),(32,'D',30),(31,'D',20)]}, ['id','company','salary'], [[90,'A',10],[10,'B',100],[11,'B',200],[22,'C',200],[31,'D',20],[32,'D',30]]),
   ('乱序ID、重复极值与双人并列', 'Company E six rows has duplicated low/high salaries but unique center 20/30, selecting ids 8/3. Company F has two tied employees and both must remain; no tie crosses a median selection boundary.', {'Employee': [(99,'E',40),(8,'E',20),(100,'E',10),(3,'E',30),(1,'E',40),(9,'E',10),(50,'F',0),(2,'F',0)]}, ['id','company','salary'], [[8,'E',20],[3,'E',30],[50,'F',0],[2,'F',0]])]},
}


def wrong_probe(problem_id, ordinal, answer):
    if problem_id == 1:
        return answer.replace('LEFT JOIN', 'INNER JOIN'), 'Inner join loses every unmatched person.'
    if problem_id == 3:
        if ordinal == 2:
            return answer.replace('DISTINCT ', ''), 'Repeated highest salary wrongly consumes the second salary slot.'
        return 'SELECT DISTINCT Salary AS second_highest_salary FROM Employee ORDER BY Salary DESC LIMIT 1 OFFSET 1', 'Returns zero rows instead of a scalar NULL when second salary is missing.'
    if problem_id == 4:
        if ordinal == 2:
            return answer.replace('DENSE_RANK()', 'RANK()'), 'Rank gaps appear after tied scores.'
        return answer.replace('ORDER BY score DESC', 'ORDER BY ROUND(score,0) DESC'), 'Integer rounding merges zero and 0.01 ranks.'
    if problem_id == 6:
        return answer.replace('Worker.salary > Manager.salary', 'Worker.salary >= Manager.salary'), 'Equal-paid workers do not earn more than their managers.'
    if problem_id == 7:
        return answer.replace('COUNT(*) > 1', 'COUNT(*) = 2') if ordinal == 2 else 'SELECT email FROM Person', 'Exactly-two restriction loses triple duplicate; no duplicate filter returns singletons.'
    if problem_id == 8:
        return answer.replace('LEFT JOIN', 'INNER JOIN'), 'Inner join cannot return customers without orders.'
    if problem_id == 9:
        return answer.replace('PARTITION BY Employee.departmentId', 'PARTITION BY Department.name') if ordinal == 2 else answer.replace('WHERE salary = max_salary','WHERE salary = max_salary AND salary > 0'), 'Department names are not unique; zero salary can still be the department maximum.'
    if problem_id == 10:
        return answer.replace('DENSE_RANK()', 'RANK()') if ordinal == 2 else answer.replace('PARTITION BY Employee.departmentId',''), 'Tied ranks cannot consume distinct-salary slots; ranks reset per department.'
    if problem_id == 12:
        return answer.replace('DATE_SUB(Today.recordDate, INTERVAL 1 DAY) = Yesterday.recordDate', 'Today.id = Yesterday.id + 1'), 'Calendar adjacency does not imply adjacent row IDs.'
    if problem_id == 13:
        return answer.replace("  AND Drivers.banned = 'No'", ''), 'Trips with banned drivers are ineligible, even when clients are active.'
    if problem_id == 14:
        return answer.replace('MIN(event_date)', 'MAX(event_date)'), 'Latest login is not the first login.'
    if problem_id == 15:
        return 'SELECT player_id, MIN(device_id) AS device_id FROM Activity GROUP BY player_id' if ordinal == 2 else answer.replace('ORDER BY event_date','ORDER BY event_date DESC'), 'Device IDs do not encode chronology; last device is not first device.'
    if problem_id == 16:
        return answer.replace('Activity.event_date >= PrevActivity.event_date', 'Activity.event_date > PrevActivity.event_date'), 'Cumulative games must include current event, and first events cannot disappear.'
    if problem_id == 17:
        if ordinal == 2:
            return answer.replace('COUNT(DISTINCT Activity.player_id)', 'COUNT(*)'), 'Denominator counts distinct players, not activity rows.'
        return "SELECT ROUND(COUNT(DISTINCT a.player_id)/(SELECT COUNT(DISTINCT player_id) FROM Activity),2) AS fraction FROM Activity a JOIN Activity b ON a.player_id=b.player_id AND DATEDIFF(a.event_date,b.event_date)=1", 'A later consecutive-day pair does not imply first-day next-day retention.'
    if problem_id == 18:
        return 'SELECT e.id,e.company,e.salary FROM Employee e WHERE e.salary=(SELECT MIN(x.salary) FROM Employee x WHERE x.company=e.company)', 'Minimum salary employees are not the middle employee rows.'
    raise ValueError(problem_id)


def main():
    data = json.loads(pathlib.Path('staging/three-case-problems.json').read_text(encoding='utf8'))
    source = {p['id']: p for p in data['problems']}
    output = []
    for problem_id, design in DESIGNS.items():
        problem = source[problem_id]
        entry = {'problemId': problem_id, 'title': problem['title'], 'constraintsReview': design['constraintsReview'], 'cases': []}
        for ordinal, (label, rationale, tables, columns, rows) in enumerate(design['cases'], 2):
            wrong_sql, why_wrong = wrong_probe(problem_id, ordinal, problem['answer_sql'])
            entry['cases'].append({'ordinal': ordinal, 'label': label, 'rationale': rationale,
                                   'initSql': fixture(problem, tables), 'expectedColumns': columns, 'expectedRows': rows,
                                   'expectedDerivation': rationale, 'wrongSql': wrong_sql, 'whyWrong': why_wrong})
        output.append(entry)
    destination = pathlib.Path('outputs/testcases/designed-low.json')
    destination.parent.mkdir(parents=True, exist_ok=True)
    destination.write_text(json.dumps(output, ensure_ascii=False, indent=2)+'\n', encoding='utf8')
    print(f'Designed {len(output)} problems / {sum(len(p["cases"]) for p in output)} edge datasets: {destination}')


if __name__ == '__main__':
    main()
