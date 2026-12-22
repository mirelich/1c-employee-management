from lxml import etree as E
from pathlib import Path
from uuid import uuid4
import hashlib, zipfile, shutil
P=Path('work/Кадры'); C=P/'Конфигурация'; C.mkdir(exist_ok=True)
md='http://v8.1c.ru/8.3/MDClasses'; v8='http://v8.1c.ru/8.1/data/core'; xr='http://v8.1c.ru/8.3/xcf/readable'; xsi='http://www.w3.org/2001/XMLSchema-instance'; ns={None:md,'v8':v8,'xr':xr,'xs':'http://www.w3.org/2001/XMLSchema','xsi':xsi,'cfg':'http://v8.1c.ru/8.1/data/enterprise/current-config','app':'http://v8.1c.ru/8.2/managed-application/core'}
uid=lambda:str(uuid4())
def el(parent,tag,val=None,**attrs):
    if ':' in tag:
        pref,tag=tag.split(':'); n=ns[pref]
    else:n=md
    x=E.SubElement(parent,'{'+n+'}'+tag,**attrs)
    if val is not None:x.text=str(val)
    return x
def local(p,tag,s):
    t=el(p,tag); i=el(t,'v8:item');el(i,'v8:lang','ru');el(i,'v8:content',s)
def props(o,n,s):
    p=el(o,'Properties');el(p,'Name',n);local(p,'Synonym',s);el(p,'Comment');return p
def setp(p,d):
    for k,v in d.items():el(p,k,v)
def refs(p,tag,items):
    t=el(p,tag)
    for i in items:el(t,'xr:Item',i,**{'{'+xsi+'}type':'xr:MDObjectRef'})
def root(kind,n,s,types=()):
    r=E.Element('{'+md+'}MetaDataObject',nsmap=ns,version='2.17');o=el(r,kind,uuid=uid())
    if types:
        ii=el(o,'InternalInfo')
        for typ in types:
            g=el(ii,'xr:GeneratedType',name=kind+typ+'.'+n,category=typ);el(g,'xr:TypeId',uid());el(g,'xr:ValueId',uid())
    return r,o,props(o,n,s)
def write(r,path):
    path.parent.mkdir(parents=True,exist_ok=True);path.write_bytes(E.tostring(r,encoding='UTF-8',xml_declaration=True,pretty_print=True))
entries=[]
def obj(kind,n,s,types=()):
    r,o,p=root(kind,n,s,types);entries.append((kind,n,r,o));return r,o,p
dirs={'Language':'Languages','Catalog':'Catalogs','Document':'Documents','InformationRegister':'InformationRegisters','DocumentJournal':'DocumentJournals','Report':'Reports','Subsystem':'Subsystems','CommonModule':'CommonModules'}
def field(ch,name,s,typ,kind='Attribute',required=False):
    a=el(ch,kind,uuid=uid());p=props(a,name,s);t=el(p,'Type')
    if typ.startswith('str'):
        el(t,'v8:Type','xs:string');q=el(t,'v8:StringQualifiers');el(q,'v8:Length',typ[3:]);el(q,'v8:AllowedLength','Variable')
    elif typ=='date':
        el(t,'v8:Type','xs:dateTime');q=el(t,'v8:DateQualifiers');el(q,'v8:DateFractions','Date')
    elif typ=='bool':el(t,'v8:Type','xs:boolean')
    elif typ=='num':
        el(t,'v8:Type','xs:decimal');q=el(t,'v8:NumberQualifiers');setp(q,{}) ;el(q,'v8:Digits','5');el(q,'v8:FractionDigits','0');el(q,'v8:AllowedSign','Nonnegative')
    else:el(t,'v8:Type','cfg:CatalogRef.'+typ)
    if kind=='Attribute':el(p,'FillChecking','ShowError' if required else 'DontCheck')
    if kind=='Dimension':setp(p,{'MainFilter':'true','DenyIncompleteValues':'true','Indexing':'Index'})
    return a
r,o,p=obj('Language','Русский','Русский');el(p,'LanguageCode','ru')
cats={'Сотрудники':('Сотрудники (личные карточки)',[('ДатаРождения','Дата рождения','date'),('Телефон','Телефон','str30'),('ЭлектроннаяПочта','Электронная почта','str100'),('Адрес','Адрес','str200'),('Образование','Образование','str120')]), 'Подразделения':('Подразделения',[]),'Должности':('Должности',[])}
for n,(s,fs) in cats.items():
    r,o,p=obj('Catalog',n,s,['Object','Ref','Selection','List','Manager'])
    setp(p,{'Hierarchical':'false','CodeLength':'9','CodeType':'String','CodeAllowedLength':'Variable','CodeSeries':'WholeCatalog','DescriptionLength':'100','CheckUnique':'true','Autonumbering':'true','DefaultPresentation':'AsDescription','UseStandardCommands':'true','EditType':'InDialog'})
    ch=el(o,'ChildObjects')
    for f in fs:field(ch,*f)
    if n=='Сотрудники':local(p,'ObjectPresentation','Личная карточка сотрудника')
docs={'ПриемНаРаботу':('Приём на работу',[('Подразделение','Подразделение','Подразделения'),('Должность','Должность','Должности')]),'КадровыйПеревод':('Кадровый перевод',[('Подразделение','Новое подразделение','Подразделения'),('Должность','Новая должность','Должности')]),'Увольнение':('Увольнение',[('Причина','Причина увольнения','str150')]),'Отпуск':('Отпуск',[('ДатаНачала','Начало отпуска','date'),('ДатаОкончания','Окончание отпуска','date'),('ВидОтпуска','Вид отпуска','str80'),('Дней','Календарных дней','num')])}
for n,(s,fs) in docs.items():
    r,o,p=obj('Document',n,s,['Object','Ref','Selection','List','Manager']);setp(p,{'UseStandardCommands':'true','NumberType':'String','NumberLength':'9','NumberAllowedLength':'Variable','NumberPeriodicity':'Year','CheckUnique':'true','Autonumbering':'true','Posting':'Allow','RealTimePosting':'Deny','RegisterRecordsDeletion':'AutoDeleteOnUnpost','RegisterRecordsWritingOnPost':'WriteSelected'})
    refs(p,'RegisterRecords',['InformationRegister.'+('ОтпускаСотрудников' if n=='Отпуск' else 'КадроваяИстория')])
    ch=el(o,'ChildObjects');field(ch,'Сотрудник','Сотрудник','Сотрудники',required=True)
    for f in fs:field(ch,*f,required=f[0]!='Дней')
for n,s,fs in [('КадроваяИстория','Кадровая история',[('Подразделение','Подразделение','Подразделения'),('Должность','Должность','Должности'),('Работает','Работает','bool')]),('ОтпускаСотрудников','Отпуска сотрудников',[('ДатаНачала','Начало отпуска','date'),('ДатаОкончания','Окончание отпуска','date'),('ВидОтпуска','Вид отпуска','str80'),('Дней','Календарных дней','num')])]:
    r,o,p=obj('InformationRegister',n,s,['Record','Manager','Selection','List','RecordSet','RecordKey'])
    setp(p,{'UseStandardCommands':'true','InformationRegisterPeriodicity':'Second','WriteMode':'RecorderSubordinate','MainFilterOnPeriod':'true'})
    ch=el(o,'ChildObjects')
    for f in fs:field(ch,*f,kind='Resource')
    field(ch,'Сотрудник','Сотрудник','Сотрудники',kind='Dimension')
r,o,p=obj('DocumentJournal','РеестрПриказов','Реестр кадровых приказов',['Selection','List','Manager']);el(p,'UseStandardCommands','true');refs(p,'RegisteredDocuments',['Document.'+n for n in docs]);ch=el(o,'ChildObjects');a=el(ch,'Column',uuid=uid());p=props(a,'Сотрудник','Сотрудник');el(p,'Indexing','Index');refs(p,'References',['Document.'+n+'.Attribute.Сотрудник' for n in docs])
r,o,p=obj('CommonModule','КадровыйУчет','Кадровый учёт');setp(p,{'Global':'false','ClientManagedApplication':'false','Server':'true','ExternalConnection':'false','ClientOrdinaryApplication':'false','ServerCall':'false','Privileged':'false','ReturnValuesReuse':'DontUse'})
query="""ВЫБРАТЬ
    С.Код КАК ТабельныйНомер,
    С.Наименование КАК ФИО,
    С.ДатаРождения КАК ДатаРождения,
    С.Телефон КАК Телефон,
    И.Подразделение КАК Подразделение,
    И.Должность КАК Должность,
    ВЫБОР КОГДА И.Работает = ИСТИНА ТОГДА "Работает"
        КОГДА И.Работает = ЛОЖЬ ТОГДА "Уволен"
        ИНАЧЕ "Не принят" КОНЕЦ КАК Статус
ИЗ Справочник.Сотрудники КАК С
    ЛЕВОЕ СОЕДИНЕНИЕ РегистрСведений.КадроваяИстория.СрезПоследних(, ) КАК И
    ПО С.Ссылка = И.Сотрудник
ГДЕ НЕ С.ПометкаУдаления
УПОРЯДОЧИТЬ ПО ФИО"""
r,o,p=obj('Report','РеестрЛичныхКарточек','Реестр личных карточек',['Object','Manager']);setp(p,{'UseStandardCommands':'true','MainDataCompositionSchema':'Report.РеестрЛичныхКарточек.Template.ОсновнаяСхема'});ch=el(o,'ChildObjects');t=el(ch,'Template',uuid=uid());p=props(t,'ОсновнаяСхема','Основная схема');el(p,'TemplateType','DataCompositionSchema')
# DCS: detail rows and selected fields.
dcs='http://v8.1c.ru/8.1/data-composition-system/schema'; ds='http://v8.1c.ru/8.1/data-composition-system/settings'
rootd=E.Element('{'+dcs+'}DataCompositionSchema',nsmap={None:dcs,'dcsset':ds,'dcscom':'http://v8.1c.ru/8.1/data-composition-system/common','dcscor':'http://v8.1c.ru/8.1/data-composition-system/core','v8':v8,'xsi':xsi,'xs':ns['xs']})
def de(p,n,v=None,typ=None):
    if ':' in n:_,n=n.split(':');uri=ds
    else:uri=dcs
    x=E.SubElement(p,'{'+uri+'}'+n)
    if v is not None:x.text=v
    if typ:x.set('{'+xsi+'}type',typ)
    return x
a=de(rootd,'dataSource');de(a,'name','Источник');de(a,'dataSourceType','Local');a=de(rootd,'dataSet',typ='DataSetQuery');de(a,'name','Карточки')
ff=['ТабельныйНомер','ФИО','ДатаРождения','Телефон','Подразделение','Должность','Статус']
for f in ff:
    t=de(a,'field',typ='DataSetFieldField');de(t,'dataPath',f);de(t,'field',f)
de(a,'dataSource','Источник');de(a,'query',query)
a=de(rootd,'settingsVariant');de(a,'dcsset:name','Основной');pres=de(a,'dcsset:presentation',typ='v8:LocalStringType');i=E.SubElement(pres,'{'+v8+'}item');E.SubElement(i,'{'+v8+'}lang').text='ru';E.SubElement(i,'{'+v8+'}content').text='Основной';st=de(a,'dcsset:settings');sel=de(st,'dcsset:selection')
for f in ff:
    t=de(sel,'dcsset:item',typ='dcsset:SelectedItemField');de(t,'dcsset:field',f)
group=de(st,'dcsset:item',typ='dcsset:StructureItemGroup');de(group,'dcsset:groupItems');de(group,'dcsset:selection').append(E.Element('{'+ds+'}item',**{'{'+xsi+'}type':'dcsset:SelectedItemAuto'}))
write(rootd,C/'Reports/РеестрЛичныхКарточек/Templates/ОсновнаяСхема/Ext/Template.xml')
r,o,p=obj('Subsystem','КадровыйУчет','Управление сотрудниками');setp(p,{'IncludeHelpInContents':'false','IncludeInCommandInterface':'true'});refs(p,'Content',[k+'.'+n for k,n,_,_ in entries if k in ['Catalog','Document','InformationRegister','DocumentJournal','Report']])
# configuration metadata
r=E.Element('{'+md+'}MetaDataObject',nsmap=ns,version='2.17');o=el(r,'Configuration',uuid=uid());ii=el(o,'InternalInfo')
for cl in ['9cd510cd-abfc-11d4-9434-004095e12fc7','9fcd25a0-4822-11d4-9414-008048da11f9','e3687481-0a87-462c-a166-9f34594f9bba','9de14907-ec23-4a07-96f0-85521cb6b53b','51f2d5d8-ea4d-4064-8892-82951750031e','e68182ea-4237-4383-967f-90c1e3370bc7']:
    t=el(ii,'xr:ContainedObject');el(t,'xr:ClassId',cl);el(t,'xr:ObjectId',uid())
p=props(o,'УправлениеСотрудниками','Управление сотрудниками');setp(p,{'DefaultRunMode':'ManagedApplication','ScriptVariant':'Russian','Version':'1.0','DefaultLanguage':'Language.Русский','DataLockControlMode':'Managed','InterfaceCompatibilityMode':'Taxi','CompatibilityMode':'Version8_3_24'})
ch=el(o,'ChildObjects')
order=['Language','Subsystem','CommonModule','Catalog','Document','DocumentJournal','Report','InformationRegister']
for k,n,x,y in sorted(entries,key=lambda m:(order.index(m[0]),m[1])):
    el(ch,k,n);write(x,C/dirs[k]/(n+'.xml'))
write(r,C/'Configuration.xml')
(P/'Запрос_реестра_личных_карточек.txt').write_text(query,encoding='utf-8')
def bsl(path,content):
    q=C/path;q.parent.mkdir(parents=True,exist_ok=True);q.write_text(content,encoding='utf-8-sig')
bsl(Path('CommonModules/КадровыйУчет/Ext/Module.bsl'),'''Функция ПоследнееСостояние(Сотрудник, ИсключитьДокумент) Экспорт
    Запрос = Новый Запрос;
    Запрос.Текст =
    "ВЫБРАТЬ ПЕРВЫЕ 1
    | И.Период КАК Период, И.Работает КАК Работает,
    | И.Подразделение КАК Подразделение, И.Должность КАК Должность
    |ИЗ РегистрСведений.КадроваяИстория КАК И
    |ГДЕ И.Сотрудник = &Сотрудник И И.Регистратор <> &Документ И И.Активность
    |УПОРЯДОЧИТЬ ПО И.Период УБЫВ";
    Запрос.УстановитьПараметр("Сотрудник", Сотрудник);
    Запрос.УстановитьПараметр("Документ", ИсключитьДокумент);
    В = Запрос.Выполнить().Выбрать();
    Если В.Следующий() Тогда
        Возврат Новый Структура("Период,Работает,Подразделение,Должность",
            В.Период, В.Работает, В.Подразделение, В.Должность);
    КонецЕсли;
    Возврат Неопределено;
КонецФункции

Процедура ЗаблокироватьСотрудника(Сотрудник) Экспорт
    Блокировка = Новый БлокировкаДанных;
    Элемент = Блокировка.Добавить("РегистрСведений.КадроваяИстория");
    Элемент.Режим = РежимБлокировкиДанных.Исключительный;
    Элемент.УстановитьЗначение("Сотрудник", Сотрудник);
    Блокировка.Заблокировать();
КонецПроцедуры

Процедура Ошибка(Текст, Отказ) Экспорт
    Отказ = Истина;
    Сообщение = Новый СообщениеПользователю;
    Сообщение.Текст = Текст;
    Сообщение.Сообщить();
КонецПроцедуры

Функция ЕстьПересечениеОтпуска(Сотрудник, Начало, Конец, Документ) Экспорт
    Запрос = Новый Запрос;
    Запрос.Текст =
    "ВЫБРАТЬ ПЕРВЫЕ 1 О.Регистратор
    |ИЗ РегистрСведений.ОтпускаСотрудников КАК О
    |ГДЕ О.Сотрудник = &Сотрудник И О.Регистратор <> &Документ
    |И О.Активность И О.ДатаНачала <= &Конец И О.ДатаОкончания >= &Начало";
    Запрос.УстановитьПараметр("Сотрудник", Сотрудник);
    Запрос.УстановитьПараметр("Документ", Документ);
    Запрос.УстановитьПараметр("Начало", Начало);
    Запрос.УстановитьПараметр("Конец", Конец);
    Возврат НЕ Запрос.Выполнить().Пустой();
КонецФункции
''')
for n in docs:
    base='''Процедура ОбработкаПроведения(Отказ, РежимПроведения)
    Если НЕ ЗначениеЗаполнено(Сотрудник) Тогда
        КадровыйУчет.Ошибка("Выберите сотрудника.", Отказ);
        Возврат;
    КонецЕсли;
    КадровыйУчет.ЗаблокироватьСотрудника(Сотрудник);
    Состояние = КадровыйУчет.ПоследнееСостояние(Сотрудник, Ссылка);
'''
    if n!='Отпуск':
        base+='''    Если Состояние <> Неопределено И Состояние.Период >= Дата Тогда
        КадровыйУчет.Ошибка("Проведите кадровые приказы в хронологическом порядке.", Отказ);
        Возврат;
    КонецЕсли;
'''
        cond='Состояние <> Неопределено И Состояние.Работает' if n=='ПриемНаРаботу' else 'Состояние = Неопределено ИЛИ НЕ Состояние.Работает'
        msg='Сотрудник уже принят.' if n=='ПриемНаРаботу' else 'Сотрудник не работает.'
        base+=f'''    Если {cond} Тогда
        КадровыйУчет.Ошибка("{msg}", Отказ);
        Возврат;
    КонецЕсли;
'''
        if n=='Увольнение':
            base+='''    Если НЕ ЗначениеЗаполнено(Причина) Тогда
        КадровыйУчет.Ошибка("Укажите причину увольнения.", Отказ);
        Возврат;
    КонецЕсли;
    Если КадровыйУчет.ЕстьПересечениеОтпуска(Сотрудник, НачалоДня(Дата), Дата(3999,12,31), Ссылка) Тогда
        КадровыйУчет.Ошибка("Сначала отмените будущие или текущие отпуска.", Отказ);
        Возврат;
    КонецЕсли;
'''
        else:
            base+='''    Если НЕ ЗначениеЗаполнено(Подразделение) ИЛИ НЕ ЗначениеЗаполнено(Должность) Тогда
        КадровыйУчет.Ошибка("Укажите подразделение и должность.", Отказ);
        Возврат;
    КонецЕсли;
'''
        base+='''    Движения.КадроваяИстория.Записывать = Истина;
    Запись = Движения.КадроваяИстория.Добавить();
    Запись.Период = Дата;
    Запись.Сотрудник = Сотрудник;
'''
        base+=('    Запись.Подразделение = Состояние.Подразделение;\n    Запись.Должность = Состояние.Должность;\n    Запись.Работает = Ложь;\n' if n=='Увольнение' else '    Запись.Подразделение = Подразделение;\n    Запись.Должность = Должность;\n    Запись.Работает = Истина;\n')
    else:
        base+='''    Если Состояние = Неопределено ИЛИ НЕ Состояние.Работает Тогда
        КадровыйУчет.Ошибка("Отпуск возможен только для работающего сотрудника.", Отказ);
        Возврат;
    КонецЕсли;
    Если НЕ ЗначениеЗаполнено(ДатаНачала) ИЛИ НЕ ЗначениеЗаполнено(ДатаОкончания)
        ИЛИ ДатаНачала > ДатаОкончания ИЛИ ДатаНачала < НачалоДня(Состояние.Период) Тогда
        КадровыйУчет.Ошибка("Проверьте даты отпуска.", Отказ);
        Возврат;
    КонецЕсли;
    Если КадровыйУчет.ЕстьПересечениеОтпуска(Сотрудник, ДатаНачала, ДатаОкончания, Ссылка) Тогда
        КадровыйУчет.Ошибка("Отпуск пересекается с ранее оформленным.", Отказ);
        Возврат;
    КонецЕсли;
    Движения.ОтпускаСотрудников.Записывать = Истина;
    Запись = Движения.ОтпускаСотрудников.Добавить();
    Запись.Период = Дата;
    Запись.Сотрудник = Сотрудник;
    Запись.ДатаНачала = ДатаНачала;
    Запись.ДатаОкончания = ДатаОкончания;
    Запись.ВидОтпуска = ВидОтпуска;
    Запись.Дней = Дней;
'''
    base+='КонецПроцедуры\n'
    base+='''\nПроцедура ПередЗаписью(Отказ, РежимЗаписи, РежимПроведения)
    Если ЗначениеЗаполнено(Ссылка) И Ссылка.Проведен
        И РежимЗаписи <> РежимЗаписиДокумента.ОтменаПроведения Тогда
        КадровыйУчет.Ошибка("Для исправления сначала отмените проведение.", Отказ);
        Возврат;
    КонецЕсли;
'''
    if n=='Отпуск':
        base+='''    Если ЗначениеЗаполнено(ДатаНачала) И ЗначениеЗаполнено(ДатаОкончания) И ДатаНачала <= ДатаОкончания Тогда
        Дней = Цел((НачалоДня(ДатаОкончания) - НачалоДня(ДатаНачала)) / 86400) + 1;
    Иначе
        Дней = 0;
    КонецЕсли;
'''
    base+='КонецПроцедуры\n'
    if n!='Отпуск':
        base+='''\nПроцедура ОбработкаУдаленияПроведения(Отказ)
    КадровыйУчет.ЗаблокироватьСотрудника(Сотрудник);
    Состояние = КадровыйУчет.ПоследнееСостояние(Сотрудник, Ссылка);
    Если Состояние <> Неопределено И Состояние.Период >= Дата Тогда
        КадровыйУчет.Ошибка("Сначала отмените более поздние кадровые приказы.", Отказ);
        Возврат;
    КонецЕсли;
    Если КадровыйУчет.ЕстьПересечениеОтпуска(Сотрудник, НачалоДня(Дата), Дата(3999,12,31), Ссылка) Тогда
        КадровыйУчет.Ошибка("Сначала отмените последующие отпуска.", Отказ);
    КонецЕсли;
КонецПроцедуры
'''
    bsl(Path('Documents')/n/'Ext/ObjectModule.bsl',base)
# version index, root + metadata
dinfo='http://v8.1c.ru/8.3/xcf/dumpinfo'; dr=E.Element('{'+dinfo+'}ConfigDumpInfo',nsmap={None:dinfo,'xs':ns['xs'],'xsi':xsi},format='Hierarchical',version='2.17'); cv=E.SubElement(dr,'{'+dinfo+'}ConfigVersions')
def ver(path):return hashlib.sha1(path.read_bytes()).hexdigest()
def rec(p,name,id,path=None):
    t=E.SubElement(p,'{'+dinfo+'}Metadata',name=name,id=id)
    if path:t.set('configVersion',ver(path))
    return t
rec(cv,'Configuration.УправлениеСотрудниками',o.get('uuid'),C/'Configuration.xml')
for k,n,x,y in entries:
    nm=k+'.'+n; t=rec(cv,nm,y.get('uuid'),C/dirs[k]/(n+'.xml'))
    for child in y.findall('{'+md+'}ChildObjects/*'):
        na=child.find('{'+md+'}Properties/{'+md+'}Name')
        if na is None:continue
        typ=E.QName(child).localname
        if typ=='Template':
            rec(cv,nm+'.Template.'+na.text,child.get('uuid'),None)
            rec(cv,nm+'.Template.'+na.text+'.Template',child.get('uuid')+'.0',C/'Reports/РеестрЛичныхКарточек/Templates/ОсновнаяСхема/Ext/Template.xml')
        else:rec(t,nm+'.'+typ+'.'+na.text,child.get('uuid'))
    for mod,suf in [('ObjectModule','.0'),('Module','.0')]:
        path=C/dirs[k]/n/'Ext'/(mod+'.bsl')
        if path.exists():rec(cv,nm+'.'+mod,y.get('uuid')+suf,path)
write(dr,C/'ConfigDumpInfo.xml')
# validation all XML wellformed
for f in C.rglob('*.xml'):E.parse(str(f))
print('XML files:',len(list(C.rglob('*.xml'))),'BSL files:',len(list(C.rglob('*.bsl'))))
