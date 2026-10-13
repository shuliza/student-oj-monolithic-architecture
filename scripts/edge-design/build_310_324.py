from design_helpers import PROBLEMS, case, problem, emit

out = []


def ans(pid):
    return PROBLEMS[pid]['answer_sql']


def add(pid, review, datasets, **extra):
    out.append(problem(pid, review, [case(pid, i + 2, *data) for i, data in enumerate(datasets)], **extra))


add(10032, '只统计 Year 严格大于 1989 的书；类别计数达到 2 才返回，1989 年本身被排除。', [
    ('严格年份与恰好两本', '1989 年记录不能进入统计，1990 年两本恰好达到阈值。',
     {'book_club': [(1, 1989, 'a', 'old-a', 'p', 'Gay', 'Nom'),
                    (2, 1990, 'b', 'new-a', 'p', 'Gay', 'Nom'),
                    (3, 1991, 'c', 'new-a2', 'p', 'Gay', 'Won'),
                    (4, 1989, 'd', 'old-b', 'p', 'Lesb', 'Nom'),
                    (5, 1990, 'e', 'new-b', 'p', 'Lesb', 'Nom'),
                    (6, 1990, 'f', 'c1', 'p', 'Crime', 'Nom'),
                    (7, 1990, 'g', 'c2', 'p', 'Crime', 'Nom')]},
     ['category'], [['Crime'], ['Gay']],
     'Gay has two post-1989 books (1990, 1991); Crime has two 1990 books; Lesb has only one post-1989 book.',
     ans(10032).replace('`YEAR` > 1989', '`YEAR` >= 1989'), 'Including 1989 makes Lesb reach two and incorrectly returns it.'),
    ('阈值等号与更早年份', '恰好两本应返回，三本以下的类别不能因年份外记录凑数。',
     {'book_club': [(11, 1990, 'a', 'x1', 'p', 'Exact', 'Nom'),
                    (12, 1991, 'b', 'x2', 'p', 'Exact', 'Nom'),
                    (13, 1990, 'c', 'y1', 'p', 'Solo', 'Nom'),
                    (14, 1988, 'd', 'y2', 'p', 'Solo', 'Nom'),
                    (15, 1989, 'e', 'z1', 'p', 'Old', 'Nom')]},
     ['category'], [['Exact']],
     'Exact count is exactly two after 1989; Solo has one and Old has zero.',
     ans(10032).replace('COUNT(*) >= 2', 'COUNT(*) > 2'), 'A strict greater-than threshold drops the valid count of exactly two.')])


staff = [(1, '0', 'S', 'One', 's1@x', '1'), (2, '0', 'S', 'Two', 's2@x', '2')]
customers = [(1, 'T', 'a', None, None, None, None, None), (2, 'T', 'b', None, None, None, None, None)]
products = [(1, None, 'P', None, None, 'p', None, None)]


def complaint_rows(statuses):
    return [(i + 1, 1, 1 if i % 2 == 0 else 2, 'OK', status, 'Type', None, None, 1) for i, status in enumerate(statuses)]


add(10033, '按 complaint_status_code 分组，严格超过 3 条；关联父表必须存在。', [
    ('四条边界与三条排除', '状态 A 恰好四条应返回，状态 B 三条不足阈值。',
     {'Staff': staff, 'Customers': customers, 'Products': products,
      'Complaints': complaint_rows(['A', 'A', 'A', 'A', 'B', 'B', 'B'])},
     ['complaint_status_code'], [['A']],
     'A count=4 (>3); B count=3 and is excluded.',
     ans(10033).replace('COUNT(*) > 3', 'COUNT(*) >= 3'), 'Greater-than-or-equal incorrectly includes B at the boundary.'),
    ('多个状态超过阈值', '两个状态都超过三条，分组后都必须保留。',
     {'Staff': staff, 'Customers': customers, 'Products': products,
      'Complaints': complaint_rows(['Closed'] * 5 + ['Open'] * 4)},
     ['complaint_status_code'], [['Closed'], ['Open']],
     'Closed has five rows and Open has four rows; both are strictly above three.',
     ans(10033).replace('COUNT(*) > 3', 'COUNT(*) > 4'), 'A threshold of greater than four drops the valid four-row Open group.')])


addresses = [(1, 'a', 'City', '1', 'California', 'USA'), (2, 'b', 'City', '2', 'Nevada', 'USA'),
             (3, 'c', 'City', '3', 'California', 'USA'), (4, 'd', 'City', '4', 'Texas', 'USA')]


add(10034, '通过 Customer_Addresses 与 Addresses 连接，严格匹配州名 California；同一客户的多条匹配地址会产生多行。', [
    ('州边界与无地址客户', '只有 California 地址匹配；客户没有地址不能凭客户本身入选。',
     {'Addresses': addresses[:3],
      'Customers': [(1, 'Visa', 'Alice', '111', 'a@x', None), (2, 'Visa', 'Bob', '222', 'b@x', None),
                    (3, 'Visa', 'Cara', '333', 'c@x', None)],
      'Customer_Addresses': [(1, 1, '2020-01-01', 'House', None), (2, 2, '2020-01-01', 'House', None)]},
     ['customer_name', 'customer_phone'], [['Alice', '111']],
     'Alice points to California address 1; Bob points to Nevada; Cara has no address row.',
     ans(10034).replace("= 'California'", "<> 'California'"), 'The inverted state predicate returns the Nevada customer instead.'),
    ('同客户多个加州地址保留重复行', '查询没有 DISTINCT；同一客户的两条 California 地址应产生两行。',
     {'Addresses': [addresses[0], addresses[2], addresses[3]],
      'Customers': [(10, 'Visa', 'Dana', '444', 'd@x', None), (11, 'Visa', 'Eli', '555', 'e@x', None)],
      'Customer_Addresses': [(10, 1, '2020-01-01', 'House', None), (10, 3, '2021-01-01', 'Flat', None),
                             (11, 4, '2020-01-01', 'House', None)]},
     ['customer_name', 'customer_phone'], [['Dana', '444'], ['Dana', '444']],
     'Dana has two California address links and therefore appears twice; Eli is Texas.',
     ans(10034).replace('SELECT `t1`.`customer_name`', 'SELECT DISTINCT `t1`.`customer_name`'), 'DISTINCT collapses two valid address matches into one row.')])


add(10035, '最常见支付方式按客户行数确定；并列不放入数据，结果按 customer_name 分组去重。', [
    ('唯一众数与尾部方式', 'Visa 三人最多，结果只包含 Visa 客户姓名。',
     {'Customers': [(1, 'Visa', 'A', None, None), (2, 'Visa', 'B', None, None),
                    (3, 'Visa', 'C', None, None), (4, 'Cash', 'D', None, None),
                    (5, 'Cash', 'E', None, None), (6, 'Amex', 'F', None, None)]},
     ['customer_name'], [['A'], ['B'], ['C']],
     'Visa count=3, Cash count=2, Amex count=1; only A/B/C use the modal method.',
     ans(10035).replace('ORDER BY COUNT(*) DESC', 'ORDER BY COUNT(*) ASC'), 'Ascending count selects the least common Amex method.'),
    ('重复姓名按名称去重', '同名客户行应按题目 SQL 的 GROUP BY customer_name 合并一次。',
     {'Customers': [(11, 'Visa', 'Same', None, None), (12, 'Visa', 'Same', None, None),
                    (13, 'Visa', 'Other', None, None), (14, 'Visa', 'Third', None, None),
                    (15, 'Cash', 'Cashy', None, None)]},
     ['customer_name'], [['Other'], ['Same'], ['Third']],
     'Visa is the unique modal method with four rows; Same appears twice but GROUP BY emits it once.',
     ans(10035).replace(' GROUP BY `customer_name`', ''), 'Removing the name grouping returns Same twice.')])


add(10036, '按 customer_id 分组账户数量，严格至少两个；同名客户仍按 ID 独立。', [
    ('恰好两个账户', '客户一的两个账户刚好达到阈值，客户二一个账户被排除。',
     {'Customers': [(1, 'A', None, 'X', None, None, None, None, None, None, None, None),
                    (2, 'B', None, 'Y', None, None, None, None, None, None, None, None)],
      'Accounts': [(1, 1, None, 'a', None), (2, 1, None, 'b', None), (3, 2, None, 'c', None)]},
     ['customer_first_name', 'customer_id'], [['A', 1]],
     'Customer 1 has exactly two accounts; customer 2 has one.',
     ans(10036).replace('COUNT(*) >= 2', 'COUNT(*) > 2'), 'A strict greater-than-two predicate loses the exact-two customer.'),
    ('三账户与两账户并存', '两个客户都应独立返回，即使 first_name 相同。',
     {'Customers': [(10, 'Sam', None, 'A', None, None, None, None, None, None, None, None),
                    (20, 'Sam', None, 'B', None, None, None, None, None, None, None, None)],
      'Accounts': [(10, 10, None, 'a', None), (11, 10, None, 'b', None), (12, 10, None, 'c', None),
                   (20, 20, None, 'x', None), (21, 20, None, 'y', None)]},
     ['customer_first_name', 'customer_id'], [['Sam', 10], ['Sam', 20]],
     'IDs 10 and 20 have three and two accounts respectively; grouping includes both IDs.',
     ans(10036).replace('COUNT(*) >= 2', 'COUNT(*) > 2'), 'The wrong threshold drops customer 20 with exactly two accounts.')])


add(10037, '按 product_type_code 分组，数量至少两个；NULL 也是一个合法分组值。', [
    ('类型阈值', '类型 A 恰好两件返回，类型 B 一件不返回。',
     {'Products': [(1, 'A', 'a', 1), (2, 'A', 'b', 2), (3, 'B', 'c', 3)]},
     ['product_type_code'], [['A']],
     'A count=2 and B count=1.',
     ans(10037).replace('COUNT(*) >= 2', 'COUNT(*) > 2'), 'Greater-than-two incorrectly removes the exact-two type.'),
    ('NULL 类型独立分组', '两条 NULL 类型产品也达到计数阈值，不能用非空过滤掉。',
     {'Products': [(11, None, 'n1', 1), (12, None, 'n2', 2), (13, 'X', 'x1', 3), (14, 'X', 'x2', 4),
                   (15, 'Y', 'y1', 5)]},
     ['product_type_code'], [[None], ['X']],
     'NULL group and X group each contain two products; Y contains one.',
     ans(10037).replace('FROM `Products`', 'FROM `Products` WHERE `product_type_code` IS NOT NULL'), 'Filtering NULL before grouping loses the valid NULL group.')])


add(10038, '统计 Mailshot_Campaigns 中每个 product_category 的投放数；只出现过的类别返回。', [
    ('类别计数', '类别 A 两次、类别 B 一次，分别返回各自计数。',
     {'Mailshot_Campaigns': [(1, 'A', 'a1', None, None), (2, 'A', 'a2', None, None),
                             (3, 'B', 'b1', None, None)]},
     ['product_category', 'COUNT(*)'], [['A', 2], ['B', 1]],
     'Grouping gives A=2 and B=1.',
     ans(10038).replace('COUNT(*)', 'COUNT(*) + 1'), 'Adding one inflates both independently computed counts.'),
    ('NULL 类别计数', 'NULL 类别可分组；两条 NULL 投放必须保留。',
     {'Mailshot_Campaigns': [(11, None, 'n1', None, None), (12, None, 'n2', None, None),
                             (13, 'C', 'c1', None, None)]},
     ['product_category', 'COUNT(*)'], [[None, 2], ['C', 1]],
     'The NULL category has two campaigns and C has one.',
     ans(10038).replace('FROM `Mailshot_Campaigns`', 'FROM `Mailshot_Campaigns` WHERE `product_category` IS NOT NULL'), 'A non-NULL filter removes the valid NULL category group.')])


add(10039, '按 customer_id 统计 Customers_Cards，至少两张；姓名相同的客户仍按 ID 分开。', [
    ('恰好两张卡', '客户一两张卡入选，客户二一张卡不入选。',
     {'Customers': [(1, 'A', 'One', None, None, None, None), (2, 'B', 'Two', None, None, None, None)],
      'Customers_Cards': [(1, 1, 'Debit', None, None, None, None), (2, 1, 'Credit', None, None, None, None),
                          (3, 2, 'Debit', None, None, None, None)]},
     ['customer_id', 'customer_first_name', 'customer_last_name'], [[1, 'A', 'One']],
     'Customer 1 has exactly two cards; customer 2 has one.',
     ans(10039).replace('COUNT(*) >= 2', 'COUNT(*) > 2'), 'The wrong threshold excludes the exact-two customer.'),
    ('三张与两张卡并存', '相同姓名不应合并 customer_id；两个 ID 都达到阈值。',
     {'Customers': [(10, 'Sam', 'Lee', None, None, None, None), (20, 'Sam', 'Lee', None, None, None, None)],
      'Customers_Cards': [(10, 10, 'D', None, None, None, None), (11, 10, 'C', None, None, None, None),
                          (12, 10, 'P', None, None, None, None), (20, 20, 'D', None, None, None, None),
                          (21, 20, 'C', None, None, None, None)]},
     ['customer_id', 'customer_first_name', 'customer_last_name'], [[10, 'Sam', 'Lee'], [20, 'Sam', 'Lee']],
     'Customer IDs 10 and 20 have three and two cards; grouping includes both.',
     ans(10039).replace('COUNT(*) >= 2', 'COUNT(*) > 2'), 'The wrong threshold drops ID 20 with exactly two cards.')])


add(10040, '返回从未出现在 debate_people.Affirmative 的人员；未参加任何辩论者也应保留。', [
    ('正方与反方边界', 'People 1 是正方，People 2 仅反方，People 3 未参赛；后两者返回。',
     {'people': [(1, 'D', 'A', 'P', 30), (2, 'D', 'B', 'P', 31), (3, 'D', 'C', 'P', 32)],
      'debate': [(1, '2020', 'Hall', 10)],
      'debate_people': [(1, 1, 2, 'Y')]},
     ['Name'], [['B'], ['C']],
     'Affirmative set is {1}; names B and C are not affirmative.',
     ans(10040).replace('NOT `People_id` IN', '`People_id` IN'), 'The positive IN predicate returns affirmative A instead of the complement.'),
    ('没有正方记录', '没有任何 affirmative 行时，所有 people 都是非正方。',
     {'people': [(11, 'D', 'X', 'P', 20), (12, 'D', 'Y', 'P', 21)],
      'debate': [(2, '2020', 'Hall', 10)], 'debate_people': []},
     ['Name'], [['X'], ['Y']],
     'The affirmative subquery is empty, so both people satisfy NOT IN.',
     ans(10040).replace('NOT `People_id` IN', '`People_id` IN'), 'IN on the empty affirmative set returns no rows.')])


add(10041, '按 member.Country 分组，成员数严格大于 2；每个 member 的 college_id 需引用存在的 college。', [
    ('恰好三名成员', '国家 A 三人入选，国家 B 两人不入选。',
     {'college': [(1, 'C', 'L', 'Loc')],
      'member': [(1, 'a1', 'A', 1), (2, 'a2', 'A', 1), (3, 'a3', 'A', 1),
                 (4, 'b1', 'B', 1), (5, 'b2', 'B', 1)]},
     ['Country'], [['A']],
     'A count=3 (>2), B count=2.',
     ans(10041).replace('COUNT(*) > 2', 'COUNT(*) >= 2'), 'Greater-than-or-equal incorrectly includes two-member country B.'),
    ('NULL 国家分组', '三条 NULL 国家记录也构成一个满足阈值的分组。',
     {'college': [(2, 'C', 'L', 'Loc')],
      'member': [(11, 'n1', None, 2), (12, 'n2', None, 2), (13, 'n3', None, 2),
                 (14, 'z1', 'Z', 2), (15, 'z2', 'Z', 2), (16, 'z3', 'Z', 2)]},
     ['Country'], [[None], ['Z']],
     'NULL and Z each have three members.',
     ans(10041).replace('FROM `member`', 'FROM `member` WHERE `Country` IS NOT NULL'), 'Filtering NULL removes the valid NULL country group.')])


add(10042, '按 head.born_state 分组，负责人数量至少 3；NULL 州名按 SQL 分组规则也可计数。', [
    ('州计数边界', '州 X 三位负责人入选，州 Y 两位不入选。',
     {'head': [(1, 'a', 'X', 30), (2, 'b', 'X', 31), (3, 'c', 'X', 32), (4, 'd', 'Y', 33),
               (5, 'e', 'Y', 34)]},
     ['born_state'], [['X']],
     'X count=3 and Y count=2; threshold is at least three.',
     ans(10042).replace('COUNT(*) >= 3', 'COUNT(*) > 3'), 'Strict greater-than-three drops the exact-three X group.'),
    ('NULL 出生州', '三位未知出生州也达到三人阈值。',
     {'head': [(11, 'a', None, 30), (12, 'b', None, 31), (13, 'c', None, 32),
               (14, 'd', 'Z', 33), (15, 'e', 'Z', 34), (16, 'f', 'Z', 35)]},
     ['born_state'], [[None], ['Z']],
     'NULL and Z each occur three times.',
     ans(10042).replace('FROM `head`', 'FROM `head` WHERE `born_state` IS NOT NULL'), 'A non-NULL filter loses the valid unknown-state group.')])


def store_case_rows(products, customers, orders, items):
    return {'Customers': customers, 'Products': products, 'Customer_Orders': orders, 'Order_Items': items}


add(10043, '按 product_name 分组并统计 DISTINCT customer_id，至少两个客户购买；订单重复不能代替不同客户。', [
    ('不同客户与同客户重复订单', 'P 被两客户购买；Q 虽有两订单但只有同一客户，不能入选。',
     store_case_rows([(1, 'T', 'P', 1), (2, 'T', 'Q', 2)],
                     [(1, 'V', 'C1', None, None, None, None), (2, 'V', 'C2', None, None, None, None)],
                     [(1, 1, 'OK', '2020-01-01'), (2, 2, 'OK', '2020-01-02'), (3, 1, 'OK', '2020-01-03')],
                     [(1, 1, 1), (2, 2, 1), (3, 3, 2), (4, 1, 2)]),
     ['product_name'], [['P']],
     'P has customers {1,2}; Q has only customer 1 despite two order items.',
     ans(10043).replace('COUNT(DISTINCT `t1`.`customer_id`)', 'COUNT(`t1`.`customer_id`)'), 'Counting rows instead of distinct customers incorrectly includes Q.'),
    ('同名产品跨 ID 合并', '题目按 product_name 分组；两个不同产品 ID 的同名产品由两客户购买应合并一次。',
     store_case_rows([(11, 'T', 'Combo', 1), (12, 'T', 'Combo', 2), (13, 'T', 'Solo', 3)],
                     [(11, 'V', 'A', None, None, None, None), (12, 'V', 'B', None, None, None, None)],
                     [(11, 11, 'OK', '2020-01-01'), (12, 12, 'OK', '2020-01-02'), (13, 11, 'OK', '2020-01-03')],
                     [(11, 11, 11), (12, 12, 12), (13, 13, 13)]),
     ['product_name'], [['Combo']],
     'Combo is bought by customers 11 and 12 through two product IDs; Solo has one customer.',
     ans(10043).replace('GROUP BY `t3`.`product_name`', 'GROUP BY `t2`.`product_id`'), 'Grouping by product ID yields two Combo rows instead of one name group.')])


add(10044, '返回 shop 中没有任何 stock 记录的店铺；库存表为空时所有店铺均返回。', [
    ('有库存与无库存店', '店 1 有设备库存，店 2、3 没有 stock 行。',
     {'device': [(1, 'Phone', 'C', 'v', 'a', 'OS')],
      'shop': [(1, 'With', 'L', '2020', 2020), (2, 'EmptyA', 'L', '2020', 2020), (3, 'EmptyB', 'L', '2020', 2020)],
      'stock': [(1, 1, 5)]},
     ['Shop_Name'], [['EmptyA'], ['EmptyB']],
     'Only shop 1 occurs in stock; shops 2 and 3 are absent.',
     ans(10044).replace('NOT `Shop_ID` IN', '`Shop_ID` IN'), 'The inverted predicate returns the stocked shop instead of empty shops.'),
    ('库存表为空', '没有 stock 行时，每家店都满足 NOT IN。',
     {'device': [(9, 'Tablet', 'C', 'v', 'a', 'OS')],
      'shop': [(9, 'North', 'L', '2020', 2020), (10, 'South', 'L', '2020', 2020)], 'stock': []},
     ['Shop_Name'], [['North'], ['South']],
     'The stock subquery is empty, so both shops are returned.',
     ans(10044).replace('NOT `Shop_ID` IN', '`Shop_ID` IN'), 'IN against an empty stock set returns no shops.')])


doc_struct = [(1, None, 'S'), (2, None, 'S')]


add(10045, '按 document_type_code 分组，文档数量严格大于 4；所有文档结构外键必须存在。', [
    ('五条阈值与四条排除', 'Book 五条入选，Paper 四条恰好不满足严格大于。',
     {'Document_Structures': doc_struct,
      'Documents': [(1, 1, 'Book', 1, 'b1'), (2, 1, 'Book', 1, 'b2'), (3, 1, 'Book', 1, 'b3'),
                    (4, 1, 'Book', 1, 'b4'), (5, 1, 'Book', 1, 'b5'),
                    (6, 2, 'Paper', 1, 'p1'), (7, 2, 'Paper', 1, 'p2'),
                    (8, 2, 'Paper', 1, 'p3'), (9, 2, 'Paper', 1, 'p4')]},
     ['document_type_code'], [['Book']],
     'Book count=5 (>4); Paper count=4.',
     ans(10045).replace('COUNT(*) > 4', 'COUNT(*) >= 4'), 'The >=4 probe incorrectly includes Paper at exactly four.'),
    ('多个类型超过阈值', 'Book 五条、CV 六条都应返回，不能把五误作不足。',
     {'Document_Structures': [(11, None, 'S')],
      'Documents': [(11, 11, 'Book', 1, 'b1'), (12, 11, 'Book', 1, 'b2'), (13, 11, 'Book', 1, 'b3'),
                    (14, 11, 'Book', 1, 'b4'), (15, 11, 'Book', 1, 'b5'),
                    (16, 11, 'CV', 1, 'c1'), (17, 11, 'CV', 1, 'c2'), (18, 11, 'CV', 1, 'c3'),
                    (19, 11, 'CV', 1, 'c4'), (20, 11, 'CV', 1, 'c5'), (21, 11, 'CV', 1, 'c6')]},
     ['document_type_code'], [['Book'], ['CV']],
     'Both type counts are greater than four.',
     ans(10045).replace('COUNT(*) > 4', 'COUNT(*) > 5'), 'A >5 probe drops Book with exactly five documents.')])


breed_rows = [('B', 'Breed')]
size_rows = [('S', 'Small')]
treatment_types = [('T', 'Treatment')]
owner_rows = [(1, 'O', 'N', 's', 'c', 'st', 'z', 'e', 'h', 'm')]
dog_rows = [(1, 1, '0', 'B', 'S', 'Dog', '1', None, '1', '1', None, None, None)]


def professional_tables(profs, treatments):
    return {'Breeds': breed_rows, 'Sizes': size_rows, 'Treatment_Types': treatment_types,
            'Owners': owner_rows, 'Dogs': dog_rows, 'Professionals': profs, 'Treatments': treatments}


add(10046, '返回州为 Indiana 的专业人员，或治疗记录超过 2 条；两分支由 UNION 去重。', [
    ('州条件与治疗阈值', 'Indiana 专业人员即使无治疗也返回；非 Indiana 需至少三条治疗。',
     professional_tables(
         [(1, 'Employee', 'In', 's', 'c', 'Indiana', 'z', 'InLast', 'e1', 'h', '111'),
          (2, 'Employee', 'Two', 's', 'c', 'Ohio', 'z', 'TwoLast', 'e2', 'h', '222'),
          (3, 'Employee', 'Three', 's', 'c', 'Ohio', 'z', 'ThreeLast', 'e3', 'h', '333')],
         [(i, 1, 3, 'T', None, 1) for i in range(1, 4)] + [(4, 1, 2, 'T', None, 1), (5, 1, 2, 'T', None, 1)]),
     ['professional_id', 'last_name', 'cell_number'], [[1, 'InLast', '111'], [3, 'ThreeLast', '333']],
     'ID 1 matches Indiana; ID 3 has three treatments; ID 2 has exactly two treatments and is below the strict threshold.',
     ans(10046).replace('HAVING COUNT(*) > 2', 'HAVING COUNT(*) >= 2'), 'The >=2 probe incorrectly adds non-Indiana ID 2 at the exact boundary.'),
    ('两条治疗与 UNION 去重', '非 Indiana 的两条治疗不够；Indiana 且三条治疗的人员仍只返回一行。',
     professional_tables(
         [(10, 'Employee', 'I', 's', 'c', 'Indiana', 'z', 'IndianaLast', 'e10', 'h', '1010'),
          (20, 'Employee', 'O', 's', 'c', 'Ohio', 'z', 'OhioLast', 'e20', 'h', '2020')],
         [(1, 1, 10, 'T', None, 1), (2, 1, 10, 'T', None, 1), (3, 1, 10, 'T', None, 1),
          (4, 1, 20, 'T', None, 1), (5, 1, 20, 'T', None, 1)]),
     ['professional_id', 'last_name', 'cell_number'], [[10, 'IndianaLast', '1010']],
     'ID 10 satisfies both Indiana and >2 treatments but UNION emits it once; ID 20 has only two treatments.',
     ans(10046).replace(' UNION SELECT ', ' UNION ALL SELECT '), 'UNION ALL duplicates the professional satisfying both branches.')])


emit(out)
