#!/usr/bin/env python3
"""Query-specific SpiderMan cases; full schema, legal foreign keys."""
import json,re
from pathlib import Path
import design_inventory_251_265 as b
b.DESIGNS.clear()
add=b.add
def tables(pid,**rows):
    names=re.findall(r'CREATE TABLE\s+(?:if not exists\s+)?`?(\w+)`?\s*\(',b.SOURCE[pid]['init_sql'],re.I)
    assert set(rows)<=set(names),(pid,set(rows)-set(names))
    return {name:rows.get(name,[]) for name in names}
def air(i,name):return(i,name,'Rotorcraft','100','10','10')
def match(i,airid):return(i,'Site','Country','2024-01-01','Q',1,airid)
add(10002,'Fullfive-table schema;uniqueaircraft/pilot/roundIDs;matchwinnerFKsvalid;namesgroupedexactlyasrequirement. Auxiliaryairporttablesempty.',[
 ('两次获胜端点',tables(10002,pilot=[(1,'Pilot',30)],aircraft=[air(1,'A'),air(2,'B'),air(3,'C')],**{'match':[match(1,1),match(2,1),match(3,2)]}),['Aircraft'],[['A']],'A2winsqualifies;B1winandC0fail.',('COUNT(*) >= 2','COUNT(*) > 2'),'Exactlytwo winseligible.'),
 ('同名称飞机按名称聚合',tables(10002,pilot=[(1,'Pilot',30)],aircraft=[air(1,'Same'),air(2,'Same'),air(3,'Other')],**{'match':[match(1,1),match(2,2),match(3,3)]}),['Aircraft'],[['Same']],'TwoaircraftIDswithSameeachonewincombine2byrequiredaircraftname;Otheronefails.',('GROUP BY `t1`.`Aircraft`','GROUP BY `t1`.`Aircraft_ID`, `t1`.`Aircraft`'),'Problemexplicitlygroupsaircraftname,notID.')])
def stu(i,age=20,sex='F'):return(i,'Last','First',age,sex,1,1,'ABC')
add(10003,'Three-table fullschema;student/allergyPKsunique;Has_AllergyFKsvalid. Age18excluded;noneandotherallergiespermitted.',[
 ('十八岁端点和其他过敏',tables(10003,Student=[stu(1,18),stu(2,19),stu(3,20),stu(4,21)],Allergy_Type=[('Dust','other'),('Peanut','food'),('Cat','animal')],Has_Allergy=[(3,'Dust'),(4,'Cat')]),['COUNT(*)'],[[2]],'Student1age18excluded;2noneand3Dusteligible;4animalexcluded=>2.',('`age` > 18','`age` >= 18'),'Age muststrictlyexceed18.'),
 ('食物动物均排除且多过敏不重复',tables(10003,Student=[stu(1),stu(2),stu(3)],Allergy_Type=[('Nut','food'),('Cat','animal'),('Dust','other')],Has_Allergy=[(1,'Nut'),(1,'Cat'),(2,'Dust')]),['COUNT(*)'],[[2]],'1bothprohibitedtypesexcludedonce;2otherand3noneeligible=>2.',("OR `t2`.`allergytype` = 'animal'","AND `t2`.`allergytype` = 'animal'"),'Foodoranimal exclusionneedsOR.')])
def guest(i,g):return(i,g,'First','Last','2000-01-01 00:00:00')
add(10004,'Fullsix-table apartmentschema;guestPKsunique and nullablegenderlegal. Nochildbookingrows, allFKsvalid. Uniqueaggregatecountsavoidunspecifiedorderwithin ties.',[
 ('空性别仍统计行数',tables(10004,Guests=[guest(1,None),guest(2,None),guest(3,'F')]),['gender_code','COUNT(*)'],[[None,2],['F',1]],'NULLgendertworowsgroupcount2comesbeforeFcount1.',('COUNT(*)','COUNT(`gender_code`)'),'COUNTfielddropsNULLgendersbutCOUNTstarcountspeople.'),
 ('性别人数降序而非性别字典序',tables(10004,Guests=[guest(1,'M'),guest(2,'M'),guest(3,'M'),guest(4,'F')]),['gender_code','COUNT(*)'],[['M',3],['F',1]],'M3beforeF1bycountdescending.',('ORDER BY COUNT(*) DESC','ORDER BY COUNT(*) ASC'),'Largestgroupmustappearfirst.')])
def architect(i):return(i,'A'+str(i),'CN','F')
def bridge(i,a):return(a,i,'B'+str(i),'Site',10,30)
def mill(i,a):return(a,i,'Site','M'+str(i),'Wind',2020,'Note')
add(10005,'Fullarchitect/bridge/mill schemas;primaryIDsuniqueandallarchitectFKsvalid;countconditionsEXACT, UNIONdeduplicatesarchitects.',[
 ('满足两个分支只返回一次',tables(10005,architect=[architect(1),architect(2)],bridge=[bridge(1,1),bridge(2,1)],mill=[mill(1,1),mill(2,2)]),['id','name','gender'],[[1,'A1','F'],[2,'A2','F']],'A1two bridgesandone millmatchesbothbutoneoutput;A2one millqualifies.',(' UNION ',' UNION ALL '),'Bothbranchesmustdeduplicatearchitect1.'),
 ('三桥和两磨坊不符合恰好条件',tables(10005,architect=[architect(1),architect(2),architect(3)],bridge=[bridge(1,1),bridge(2,1),bridge(3,1),bridge(4,3),bridge(5,3)],mill=[mill(1,2),mill(2,2)]),['id','name','gender'],[[3,'A3','F']],'A1threebridgesfails,A2two mills fails,A3exact2bridgespasses.',('COUNT(*) = 2','COUNT(*) >= 2'),'Exactlytwobridgesnotatleasttwo.')])
def company(i):return(i,'maintenance','C'+str(i),'Address','Details')
def engineer(i,c):return(i,c,'First','Last','Details')
def contract(i,c):return(i,c,'2024-01-01 00:00:00','2024-12-31 00:00:00','Details')
add(10006,'Complete15-tablemaintenance schema retained. Allcompany/engineer/contractPKsunique andNOTNULLcompanyFKsvalid; unusedasset/fault/skilltablesempty.',[
 ('两个分支分别满足与去重',tables(10006,Third_Party_Companies=[company(1),company(2)],Maintenance_Engineers=[engineer(1,1),engineer(2,1)],Maintenance_Contracts=[contract(1,1),contract(2,1),contract(3,2),contract(4,2)]),['company_id','company_name'],[[1,'C1'],[2,'C2']],'C1twoengineersandtwo contractsappearonce;C2onlytwocontractsstillqualifies.',(' UNION ',' UNION ALL '),'Companysatisfyingbothbranchesmustappearonce.'),
 ('工程师合同各一个不能合计',tables(10006,Third_Party_Companies=[company(1),company(2)],Maintenance_Engineers=[engineer(1,1),engineer(2,2),engineer(3,2),engineer(4,2)],Maintenance_Contracts=[contract(1,1)]),['company_id','company_name'],[[2,'C2']],'C1oneengineerandonecontractfailsbothindividualthresholds;C2threeengineerspasses.',('COUNT(*) >= 2','COUNT(*) >= 1'),'Eachbranchmustreach2individually.')])
def battle(i):return(i,'B'+str(i),'2024-01-01','A','B','Result')
def ship(i,bid):return(bid,i,'S'+str(i),'10','Type','Site','Lost')
def death(i,s,k):return(s,i,'Note',k,0)
add(10007,'Fullthree-tableFKchain valid;unique battle/ship/deathIDs;nonnegativekilled/injured. Sumkillednotrecordsorinjuries.',[
 ('十人严格端点与跨船汇总',tables(10007,battle=[battle(1),battle(2)],ship=[ship(1,1),ship(2,2),ship(3,2)],death=[death(1,1,10),death(2,2,5),death(3,3,6)]),['id','name'],[[2,'B2']],'B1exact10excluded;B2ships5+6=11included.',('> 10','>= 10'),'Exactly10doesnotexceed10.'),
 ('单船多个死亡记录相加',tables(10007,battle=[battle(1),battle(2)],ship=[ship(1,1),ship(2,2)],death=[death(1,1,6),death(2,1,6),death(3,2,1)]),['id','name'],[[1,'B1']],'B1twoincidentrows6+6=12passesdespiteeach6;B2onefails.',('SUM(`t3`.`killed`)','MAX(`t3`.`killed`)'),'Sumallrecordsnotlargestincident.')])
def address():return(1,'Line',None,None,'City','Zip','State','CN','Details')
def pupil():return(1,1,'First',None,'Last','100','a@a','2024-01-01 00:00:00',None,'Details')
def incident(i,t):return(i,t,1,'2024-01-01 00:00:00','2024-01-01 01:00:00','Summary','Advice','Details')
add(10008,'Full11-table schema retained;address/student/incident/typePKsuniqueandallNOTNULLFKsvalid. Uniquehighesttypeavoidsunspecifiedties;referencedunusedtypeallowed.',[
 ('出现频率不是事件类型字典序',tables(10008,Addresses=[address()],Students=[pupil()],Ref_Incident_Type=[('A','Low'),('Z','High'),('N','None')],Behavior_Incident=[incident(1,'A'),incident(2,'Z'),incident(3,'Z')]),['incident_type_code','incident_type_description'],[['Z','High']],'Z2incidentsbeatsA1;N0doesnotjoin.',('ORDER BY COUNT(*) DESC','ORDER BY COUNT(*) ASC'),'Mostfrequentrequiresdescendingcount.'),
 ('相同描述的类型仍分别统计',tables(10008,Addresses=[address()],Students=[pupil()],Ref_Incident_Type=[('A','Same'),('B','Same'),('C','Other')],Behavior_Incident=[incident(1,'A'),incident(2,'A'),incident(3,'B'),incident(4,'C'),incident(5,'C'),incident(6,'C')]),['incident_type_code','incident_type_description'],[['C','Other']],'Ccount3beatsA2andB1;same descriptionsnot merged.',('ORDER BY COUNT(*) DESC','ORDER BY COUNT(*) ASC'),'Minimumfrequencyisnotmaximum.')])
add(10009,'Fullbook/publication schema;uniqueBookIDs, writerstrings;publicationFKsvalid. Multipleeditionscannotreplacebookcount.',[
 ('两本书端点和同名不同书',tables(10009,book=[(1,'Same',1,'A'),(2,'Same',1,'A'),(3,'Other',1,'B')]),['Writer'],[['A']],'WriterAhas2distinctbookrowsdespitesametitle;Bonly1.',('COUNT(*) > 1','COUNT(*) > 2'),'Two booksqualify.'),
 ('一本书多个出版不算多本',tables(10009,book=[(1,'A',1,'Solo'),(2,'B',1,'Pair'),(3,'C',1,'Pair')],publication=[(1,1,'P','2024',1),(2,1,'Q','2024',2)]),['Writer'],[['Pair']],'Soloonebookwith2publicationsfails;Pair2bookswithoutpublicationsqualifies.',"SELECT b.Writer FROM book b JOIN publication p USING(Book_ID) GROUP BY b.Writer HAVING COUNT(*)>1",'Editionsnot distinct authoredbooks.')])
def acc(i):return(i,'A'+str(i),'Linux','Web','Fiber')
add(10010,'Full3tables;uniqueaccelerator/browserPKs and compositecompatibilityPKs;allFKsvalid,positiveyears.',[
 ('两浏览器兼容端点',tables(10010,Web_client_accelerator=[acc(1),acc(2)],browser=[(1,'B1',10),(2,'B2',20)],accelerator_compatible_browser=[(1,1,2020),(1,2,2021),(2,1,2020)]),['id','Name'],[[1,'A1']],'Accelerator1twobrowsersqualifies,2onefails.',('COUNT(*) >= 2','COUNT(*) > 2'),'Exactlytwo browsersqualify.'),
 ('同名浏览器不同ID与零兼容',tables(10010,Web_client_accelerator=[acc(9),acc(1)],browser=[(1,'Same',10),(2,'Same',20)],accelerator_compatible_browser=[(9,1,2020),(9,2,2020)]),['id','Name'],[[9,'A9']],'Two browserIDsare2compatibilitiesevenwithsame name;accelerator1nonefails.',('COUNT(*) >= 2','COUNT(*) > 2'),'Namesdonotcollapsebrowseridentity.')])
def person(i,s):return(i,s,'P'+str(i),'2000',170,60)
def candidate(i,p,r):return(i,p,'Poll','2024',0,0,0,r)
add(10011,'Full2tables,uniquepeople/candidatePKs and validPeopleFKs;rates0..100orNULL, MAXmeanunique toavoidunspecifiedties.',[
 ('平均值不是最大单条',tables(10011,people=[person(1,'F'),person(2,'M')],candidate=[candidate(1,1,100),candidate(2,1,0),candidate(3,2,60)]),['sex'],[['M']],'Fmean(100+0)/2=50<M60despiteFmax100.',('AVG(`t2`.`unsure_rate`)','MAX(`t2`.`unsure_rate`)'),'Comparegroupmeansnotindividualmax.'),
 ('NULL不参与均值分母',tables(10011,people=[person(1,'F'),person(2,'M')],candidate=[candidate(1,1,60),candidate(2,1,None),candidate(3,2,40)]),['sex'],[['F']],'Fmean60ignoresNULLandbeatsM40;NULLas0wouldmakeF30.',('AVG(`t2`.`unsure_rate`)','AVG(COALESCE(`t2`.`unsure_rate`,0))'),'SQLAVGignoresunknownrate.')])
add(10012,'Complete6-table automotive schema;continent/country/makerPKsandcountry/continentFKsvalid;modelsunusedthusuniqueModelconstraintvalid.',[
 ('一个制造商也足够与多制造商去重',tables(10012,continents=[(1,'Asia')],countries=[(1,'A',1),(2,'B',1),(3,'C',1)],car_makers=[(1,'M1','Maker1',1),(2,'M2','Maker2',2),(3,'M3','Maker3',2)]),['CountryName','CountryId'],[['A',1],['B',2]],'A1makereligible;B2makersreturnsonecountry;Cnoneexcluded.',('COUNT(*) >= 1','COUNT(*) > 1'),'Onemakerissufficient.'),
 ('同名国家保持身份',tables(10012,continents=[(1,'Asia')],countries=[(1,'Same',1),(2,'Same',1)],car_makers=[(1,'M1','Maker1',1),(2,'M2','Maker2',2)]),['CountryName','CountryId'],[['Same',1],['Same',2]],'BothuniqueCountryIDswithsamenameand1makereachremain.',('COUNT(*) >= 1','COUNT(*) > 1'),'One-maker countriesmustnotbedropped.')])
def film(i,d):return(i,1,1,'Film'+str(i),d,'2024','Code')
def cinema(i):return(i,'Cinema'+str(i),2000,100,'Site')
def schedule(c,f,n):return(c,f,'2024',n,10)
add(10013,'Full3-table film schema;uniqueFilm/CinemaandcompositeschedulePKs;validFKs. UniquehighestsumavoidLIMITtieambiguity.',[
 ('单次多场胜过多条排片',tables(10013,film=[film(1,'A'),film(2,'B')],cinema=[cinema(1),cinema(2)],schedule=[schedule(1,1,2),schedule(2,1,2),schedule(1,2,5)]),['directed_by'],[['B']],'A2rowswith2+2=4shows;B1row5showshighest.',('SUM(`t1`.`show_times_per_day`)','COUNT(*)'),'Showcountweightedperrownotnumberofschedule rows.'),
 ('跨电影导演汇总',tables(10013,film=[film(1,'A'),film(2,'A'),film(3,'B')],cinema=[cinema(1)],schedule=[schedule(1,1,3),schedule(1,2,3),schedule(1,3,5)]),['directed_by'],[['A']],'DirectorAfilms3+3=6beatsB5thoughAeachfilm3.',('SUM(`t1`.`show_times_per_day`)','MAX(`t1`.`show_times_per_day`)'),'Sumallfilmsnotmaxonefilm.')])
def city(i,n):return(i,n,'字','Zi',100,1)
def temp(i,f,j):return(i,0,f,0,0,j,0,0,0,0,0,0)
def game(i):return(i,'2024','Venue','1-0','Win','Cup')
add(10014,'Full4tables,uniquecity/match/temperature/yearPKs andvalidFKs. CitynamesprojectedviaUNIONdedup;strictFeb>Jun.',[
 ('双分支去重和相等温度',tables(10014,city=[city(1,'A'),city(2,'B'),city(3,'C')],temperature=[temp(1,20,10),temp(2,10,10)],**{'match':[game(1)],'hosting_city':[(2024,1,1),(2025,1,3)]}),['city'],[['A'],['C']],'Atemperatureandhostingmatchesonce;Bequaltemperatureexcluded;Conlyhostingpasses.',(' UNION ',' UNION ALL '),'Citymatchingbothbranchesshouldappearonce.'),
 ('较冷二月仍可主办且同名去重',tables(10014,city=[city(1,'Same'),city(2,'Same'),city(3,'Equal')],temperature=[temp(1,5,10),temp(2,20,10),temp(3,10,10)],**{'match':[game(1)],'hosting_city':[(2024,1,1)]}),['city'],[['Same']],'City1hostingandcity2Feb>JunbothprojectSamethusonce;Equalexcluded.',('`t2`.`Feb` > `t2`.`Jun`','`t2`.`Feb` >= `t2`.`Jun`'),'EqualFebJunshouldnotqualify.')])
def mountain(i,c):return(i,'M'+str(i),1000,100,'Range',c)
add(10015,'Fullmountain/climber schemas;uniquePKs and validMountainFKs;counts mountainrecordsnot climbers.',[
 ('两座山峰端点',tables(10015,mountain=[mountain(1,'A'),mountain(2,'A'),mountain(3,'B')]),['Country'],[['A']],'A2mountainsqualifies;B1fails.',('COUNT(*) > 1','COUNT(*) > 2'),'Morethanoneincludestwo.'),
 ('多登山者不代表多山',tables(10015,mountain=[mountain(1,'A'),mountain(2,'B'),mountain(3,'B')],climber=[(1,'C1','A','1h',1,1),(2,'C2','A','2h',1,1)]),['Country'],[['B']],'Aonemountainwith2climbersfails;B2mountainswithoutclimberseligible.',"SELECT m.Country FROM mountain m JOIN climber c USING(Mountain_ID) GROUP BY m.Country HAVING COUNT(*)>1",'Climbermultiplicitymustnotreplace mountaincount.')])
add(10016,'Full3-tableclub schema;uniqueStudent/ClubPKs, legalmemberFKs andno duplicate memberships;singlemaxfemaleclub avoids unspecifiedties.',[
 ('女性人数而非总人数',tables(10016,Student=[stu(1,20,'F'),stu(2,20,'F'),stu(3,20,'F'),stu(4,20,'M'),stu(5,20,'M'),stu(6,20,'M')],Club=[(1,'A','Desc','Site'),(2,'B','Desc','Site')],Member_of_club=[(1,1,'Member'),(2,1,'Member'),(3,2,'Member'),(4,2,'Member'),(5,2,'Member'),(6,2,'Member')]),['clubname'],[['A']],'A2femaleoutof2beatsB1femaleoutof4.',("WHERE `t3`.`sex` = 'F'",''),'Countfemaleonlynottotalmembers.'),
 ('没有女性的社团排除',tables(10016,Student=[stu(1,20,'F'),stu(2,20,'M')],Club=[(1,'A','Desc','Site'),(2,'B','Desc','Site')],Member_of_club=[(1,1,'Member'),(2,2,'Member')]),['clubname'],[['A']],'Aonefemale;Bonlymalehasnofemaleandcannotwin.',("`t3`.`sex` = 'F'","`t3`.`sex` = 'M'"),'GenderfiltermustbeF.')])
if __name__=='__main__':
 target=Path('outputs/testcases/designed-281-295.json');target.write_text(json.dumps(b.DESIGNS,ensure_ascii=False,indent=2)+'\n');print(len(b.DESIGNS),target)
