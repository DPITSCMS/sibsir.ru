import html
import re
from decimal import Decimal
from django.utils import timezone
from .utils import amount_in_words


RUSSIAN_MONTHS_GENITIVE = {
    1: "января",
    2: "февраля",
    3: "марта",
    4: "апреля",
    5: "мая",
    6: "июня",
    7: "июля",
    8: "августа",
    9: "сентября",
    10: "октября",
    11: "ноября",
    12: "декабря",
}


def format_russian_date(dt):
    """Форматирует дату в вид «07» декабря 2026 г."""
    if not dt:
        return "«___» _____________ 2026 г."
    month_name = RUSSIAN_MONTHS_GENITIVE.get(dt.month, "")
    return f"«{dt.day:02d}» {month_name} {dt.year} г."


def format_money(value):
    """Форматирует сумму: 12 345,67"""
    dec = Decimal(str(value or 0)).quantize(Decimal("0.01"))
    return f"{dec:,.2f}".replace(",", " ").replace(".", ",")


def format_qty(value):
    """Форматирует количество без лишних нулей после запятой."""
    dec = Decimal(str(value or 0))
    if dec == dec.to_integral():
        return str(int(dec))
    return format(dec.normalize(), "f").replace(".", ",")


CONTRACT_PLACEHOLDERS = [
    ("{{ contract_number }}", "Номер договора"),
    ("{{ contract_date }}", "Дата договора («07» декабря 2026 г.)"),
    ("{{ contract_city }}", "Город заключения договора"),
    ("{{ valid_until }}", "Срок действия договора"),
    ("{{ specification_number }}", "Номер спецификации"),
    ("{{ shipment_address }}", "Место отгрузки / поставки"),
    ("{{ supplier_full_name }}", "Поставщик: полное наименование"),
    ("{{ supplier_short_name }}", "Поставщик: краткое наименование"),
    ("{{ supplier_representative }}", "Поставщик: в лице кого (род. падеж)"),
    ("{{ supplier_basis }}", "Поставщик: действует на основании"),
    ("{{ supplier_legal_address }}", "Поставщик: юридический адрес"),
    ("{{ supplier_actual_address }}", "Поставщик: фактический адрес"),
    ("{{ supplier_inn }}", "Поставщик: ИНН"),
    ("{{ supplier_ogrn }}", "Поставщик: ОГРН / ОГРНИП"),
    ("{{ supplier_account }}", "Поставщик: расчетный счет"),
    ("{{ supplier_corr_account }}", "Поставщик: корр. счет"),
    ("{{ supplier_bik }}", "Поставщик: БИК"),
    ("{{ supplier_bank }}", "Поставщик: наименование банка"),
    ("{{ supplier_phone }}", "Поставщик: телефоны"),
    ("{{ supplier_signatory }}", "Поставщик: подписант (И.О. Фамилия)"),
    ("{{ supplier_requisites_block }}", "Поставщик: полный блок реквизитов и подписи"),
    ("{{ buyer_name }}", "Покупатель: наименование организации / ИП"),
    ("{{ buyer_representative }}", "Покупатель: в лице кого (род. падеж)"),
    ("{{ buyer_basis }}", "Покупатель: действует на основании"),
    ("{{ buyer_legal_address }}", "Покупатель: юридический адрес"),
    ("{{ buyer_actual_address }}", "Покупатель: фактический адрес / адрес доставки"),
    ("{{ buyer_inn }}", "Покупатель: ИНН"),
    ("{{ buyer_kpp }}", "Покупатель: КПП"),
    ("{{ buyer_ogrn }}", "Покупатель: ОГРН / ОГРНИП"),
    ("{{ buyer_account }}", "Покупатель: расчетный счет"),
    ("{{ buyer_corr_account }}", "Покупатель: корр. счет"),
    ("{{ buyer_bik }}", "Покупатель: БИК"),
    ("{{ buyer_bank }}", "Покупатель: наименование банка"),
    ("{{ buyer_phone }}", "Покупатель: телефон"),
    ("{{ buyer_email }}", "Покупатель: E-mail"),
    ("{{ buyer_signatory }}", "Покупатель: подписант (И.О. Фамилия)"),
    ("{{ buyer_requisites_block }}", "Покупатель: полный блок реквизитов и подписи"),
    ("{{ specification_table }}", "Таблица товаров Спецификации №1"),
    ("{{ total_amount }}", "Общая сумма спецификации (цифрами)"),
    ("{{ total_amount_words }}", "Общая сумма спецификации (прописью)"),
]


DEFAULT_CONTRACT_BODY_HTML = """<div class="contract-header-title">
<p style="text-align: center; font-weight: bold; font-size: 13pt; margin-bottom: 2px;">Договор поставки</p>
<p style="text-align: center; font-weight: bold; font-size: 13pt; margin-top: 0; margin-bottom: 12px;">товара № {{ contract_number }}</p>
<table class="contract-meta-table" style="width: 100%; border-collapse: collapse; margin-bottom: 14px;">
  <tr>
    <td style="text-align: left; border: none; padding: 0;">{{ contract_city }}</td>
    <td style="text-align: right; border: none; padding: 0;">{{ contract_date }}</td>
  </tr>
</table>
</div>

<p style="text-align: justify; text-indent: 1.25cm;">
{{ supplier_full_name }}, именуемый в дальнейшем «Поставщик», в лице {{ supplier_representative }}, действующего на основании {{ supplier_basis }}, с одной стороны, и
{{ buyer_name }}, именуемое в дальнейшем «Покупатель», в лице {{ buyer_representative }}, действующего на основании {{ buyer_basis }}, с другой стороны, именуемые в дальнейшем «Стороны», заключили настоящий договор при условии их свободного волеизъявления о нижеследующем:
</p>

<h4 style="text-align: center; font-weight: bold; margin: 14px 0 6px;">1. Предмет договора</h4>
<p>1.1. Поставщик обязуется передать в собственность Покупателя товар в количестве, на условиях и в порядке, предусмотренных настоящим договором, а Покупатель обязуется принять поставленный товар и уплатить цену в порядке и на условиях, установленных настоящим договором. Поставка товара осуществляется в соответствии с заказами Покупателя.</p>
<p>1.2. Каждая партия товара сопровождается счет-фактурой, ТН, ТТН, УПД, на усмотрение сторон.</p>
<p>1.3. Наименование, характеристики, количество поставляемого Товара определены спецификацией (далее – Спецификация), изложенной в Приложении №1 к настоящему Договору, являющемуся его неотъемлемой частью.</p>
<p>1.4. Поставщик поставляет Товар Покупателю отдельными партиями исходя из заявок, на каждую из которых составляется между Сторонами отдельная Спецификация.</p>

<h4 style="text-align: center; font-weight: bold; margin: 14px 0 6px;">2. Качество и упаковка товара</h4>
<p>2.1. Качество товара должно соответствовать ГОСТам и техническим условиям, принятым для данного вида товара и подтверждаться таможенными декларациями и сертификатами качества, предусмотренными действующим законодательством Российской Федерации.</p>
<p>2.2. Поставляемый товар должен иметь соответствующую маркировку и всю необходимую информацию на русском языке в соответствии с действующим законодательством РФ.</p>
<p>2.3. Товар должен иметь упаковку, соответствующую установленным стандартам, техническим условиям и характеру поставляемого товара.</p>
<p>2.4. За товар, пришедший в негодность в результате несоблюдения Покупателем условий хранения и транспортировки, поставщик ответственность не несёт.</p>
<p>2.5. Требования к упаковке: Упаковка должна обеспечивать сохранность Товара, обеспечивать защиту от порчи при транспортировке и хранении, упаковка должна быть завода изготовителя, целая без следов вскрытия, должна содержать всю необходимую информацию о Товаре (этикетку).</p>
<p>2.6. Поставщик гарантирует соответствие качества Товара требованиям ГОСТ, ТУ, СанПиНа, сопроводительной документации и иным требованиям, установленным законодательством РФ к данному виду Товара.</p>

<h4 style="text-align: center; font-weight: bold; margin: 14px 0 6px;">3. Сроки и порядок поставки товара</h4>
<p>3.1. Срок поставки согласовывается по каждой конкретной партии и указывается в спецификациях.</p>
<p>3.2. Поставка товара осуществляется транспортом Покупателя.</p>
<p>3.3. Датой поставки Товара считается дата передачи товара Покупателю или его полномочному представителю.</p>
<p>3.4. Право собственности на товар и риск случайной гибели товара переходят от Поставщика к Покупателю в момент передачи товара Поставщиком представителю Покупателя и подписания Сторонами товарной накладной.</p>

<h4 style="text-align: center; font-weight: bold; margin: 14px 0 6px;">4. Цена товара и порядок расчёта</h4>
<p>4.1. Цена Товара устанавливается в Спецификации к настоящему договору.</p>
<p>4.2. Все цены и расчёты указываются и производятся в рублях РФ.</p>
<p>4.3. Поставляемый по настоящему договору Товар оплачивается по цене, согласованной Сторонами в Спецификации к настоящему договору. Изменение цены на Товар возможно по письменному соглашению Сторон.</p>
<p>4.4. Покупатель обязуется оплатить Поставщику Товар в размере 100 % предоплаты согласованной в Спецификации стоимости Товара до момента отгрузки Покупателю Товара.</p>
<p>4.5. Расчёт по настоящему договору производится путём безналичного перечисления денежных средств на расчётный счёт Поставщика и (или) иным способом, не запрещённым действующим законодательством Российской Федерации.</p>
<p>4.6. Датой оплаты считается дата зачисления денег на расчётный счёт Поставщика.</p>

<h4 style="text-align: center; font-weight: bold; margin: 14px 0 6px;">5. Приёмка товара</h4>
<p>5.1. Приёмка товара по количеству, ассортименту, качеству, таре (упаковке) производится при передаче товара Покупателю вместе с необходимыми по закону сопроводительными документами.</p>
<p>5.2. В случае, когда при визуальном осмотре и подсчёте товара в процессе приёма-передачи обнаружены несоответствия товара по ассортименту, количеству, качеству Покупатель обязан немедленно сделать отметки об этом в товарной накладной, а также составить в 2 (двух) экземплярах акт о расхождении по ассортименту, количеству и качеству товара, который должен быть подписан уполномоченными представителями обеих Сторон в течение 3-х календарных дней.</p>
<p>5.3. Претензии относительно несоответствия товара ассортименту, количеству, качеству, определённым настоящим договором, должны быть направлены Покупателем в адрес Поставщика в течение 3-х календарных дней с момента получения товара. В претензии Покупатель должен указать, какие условия об ассортименте, количестве, качестве товара нарушены поставщиком и требования, предъявляемые к Поставщику в связи с нарушением им условий настоящего договора.</p>
<p>5.4. Покупатель вправе предъявить претензии Поставщику по скрытым недостаткам товара, которые не могли быть выявлены обычным способом, без вскрытия тары или упаковки или проведения соответствующей экспертизы в разумный от даты поставки срок, не превышающий 15 рабочих дней, позволяющий Поставщику, при отсутствии его вины, защищать свои интересы перед третьими лицами. Поставщик обязан заменить бракованный товар или учесть при взаиморасчетах с Покупателем. Основанием для возврата или обмена товара является Акт с указанием причины возврата и возвратная накладная, Поставщик в свою очередь обязан предоставить Покупателю корректировочную счет-фактуру. Просроченная продукция возврату и обмену не подлежит, кроме тех случаев, когда на момент передачи Товара Покупателю продукция уже была просроченной.</p>
<p>5.5. При необоснованном отказе от приёмки товара (части товара) Покупатель возмещает Поставщику убытки в виде прямого ущерба и неполученной прибыли, исходя из ставки коммерческого кредита в Банке, в котором обслуживается Покупатель.</p>
<p>5.6. Когда Покупатель отказывается от переданного ему Поставщиком товара, он обязан обеспечить его сохранность (ответственное хранение). Поставщик обязан вывезти товар, принятый покупателем на ответственное хранение в течение 7 (семи) дней.</p>

<h4 style="text-align: center; font-weight: bold; margin: 14px 0 6px;">6. Ответственность сторон</h4>
<p>6.1. За неисполнение или ненадлежащее исполнение обязательств по настоящему договору Стороны несут ответственность, предусмотренную действующим законодательством Российской Федерации.</p>
<p>6.2. При задержке оплаты Покупатель уплачивает поставщику пени в размере 0,1% от стоимости неоплаченного товара за каждый календарный день просрочки платежа.</p>
<p>6.3. В случае если Поставщик нарушил сроки поставки Товара, согласованные в спецификации, то Покупатель имеет право требовать с Поставщика пени в размере 0,1% от стоимости не поставленного товара за каждый день просрочки.</p>
<p>6.4. В случае если Покупатель не смог оплатить стоимость предыдущей партии товара, то следующая партия товара ему НЕ ПОСТАВЛЯЕТСЯ. Риск случайной гибели товара, ответственность несет собственник товара, в соответствии с гражданским законодательством РФ.</p>

<h4 style="text-align: center; font-weight: bold; margin: 14px 0 6px;">7. Разрешение споров</h4>
<p>7.1. Стороны будут стремиться к разрешению всех возможных споров и разногласий, которые могут возникнуть по настоящему Договору или в связи с ним, путём переговоров.</p>
<p>7.2. Для разрешения споров по настоящему Договору Стороны устанавливают обязательный претензионный порядок. Претензия предъявляется в письменной форме (с приложением копий всех документов), согласно действующему законодательству РФ.</p>
<p>7.3. В случае если спор, возникший между Сторонами, не может быть разрешён путём переговоров, он передаётся на рассмотрение Арбитражного суда по месту нахождения Истца.</p>

<h4 style="text-align: center; font-weight: bold; margin: 14px 0 6px;">8. ФОРС – МАЖОР</h4>
<p>8.1. Ни одна из сторон не несет ответственности перед другой стороной за невыполнение обязательств, обусловленное непреодолимой силой, возникшее помимо воли и желания Сторон и которые нельзя предвидеть или избежать, включая объявленную или фактическую войну, волнения, эпидемии, блокады, эмбарго, землетрясения, наводнения, пожары и другие стихийные бедствия.</p>
<p>8.2. Сторона, столкнувшаяся с обстоятельствами, препятствующими выполнению обязательств по настоящему Договору, должна известить другую сторону о наступлении форс-мажорных обстоятельств в письменной форме в течение 24-х часов с момента возникновения и предоставить подтверждение наступления вышеуказанных обстоятельств со стороны компетентных государственных органов или местного отделения Торгово-промышленной палаты. В случае несвоевременного информирования о возникновении вышеуказанных обстоятельств стороны лишаются права ссылаться на них как на обстоятельства непреодолимой силы.</p>

<h4 style="text-align: center; font-weight: bold; margin: 14px 0 6px;">9. ЗАВЕРЕНИЯ И ГАРАНТИИ</h4>
<p>9.1. Поставщик гарантирует, что применяет Общую систему налогообложения (ОСНО), в случае перехода на иную систему налогообложения (УСН), Поставщик обязуется уведомить Покупателя в течение 10 (Десяти) дней с момента перехода и предоставить соответствующие документы.</p>
<p>9.2. Настоящим стороны договорились в целях полноты уплаты каждой из сторон налогов и сборов, установленных действующим законодательством, а также в целях контроля и соблюдения интересов сторон при совершении органами государственной власти налогового контроля, о совершении следующих действий.</p>
<p>9.2.1. Стороны гарантируют друг другу, что являются надлежащим образом зарегистрированным на территории РФ юридическим лицом или индивидуальным предпринимателем, исполняют обязанности по уплате законно установленных налогов и сборов, предпринимают все действия, направленные на соблюдение интересов сторон, связанных с осуществлением налогового контроля, и исключающие возможность привлечения какой-либо из сторон к ответственности за нарушение законодательства о налогах и сборах и/или доначисление налогов, связанное с неправомерными действиями или бездействиями сторон по договору, должностных лиц, осуществляющих распорядительные функции для сторон по договору, а также иных лиц, которым в соответствии с волей какой-либо из сторон по договору предоставлено право осуществлять от имени этой стороны действия, направленные на уплату налогов и сборов, осуществление учета.</p>
<p>9.2.2. Руководствуясь гражданским и налоговым законодательством, Поставщик заверяет и гарантирует следующее:</p>
<ul>
  <li>он является надлежащим образом учрежденным и зарегистрированным юридическим лицом и/или надлежащим образом зарегистрированным предпринимателем;</li>
  <li>исполнительный орган Поставщика находится и осуществляет функции управления по месту нахождения (регистрации) юридического лица или индивидуального предпринимателя;</li>
  <li>для заключения и исполнения договора Поставщик получил все необходимые согласия, одобрения и разрешения, получение которых необходимо в соответствии с действующим законодательством Российской Федерации, учредительными и локальными документами;</li>
  <li>имеет законное право осуществлять вид экономической деятельности, предусмотренный договором (имеет надлежащий ОКВЭД);</li>
  <li>не существует законодательных, подзаконных нормативных и индивидуальных актов, локальных документов, а также решений органов управления, запрещающих Поставщику или ограничивающих его право заключать и исполнять договор;</li>
  <li>лицо, подписывающее (заключающее) договор от имени и по поручению Поставщика на день подписания (заключения) имеет все необходимые для такого подписания полномочия и занимает должность, указанную в преамбуле договора;</li>
  <li>Поставщик подтверждает, что обладает достаточным штатом работников, обладающих надлежащей квалификацией, соответствующей техникой и оборудованием, необходимыми для исполнения обязательств по настоящему Договору и гарантирует возмещение Покупателю в полном объеме убытков, возникших в результате нарушения этого заверения.</li>
</ul>
<p>9.2.3. Помимо вышеуказанных гарантий и заверений, руководствуясь гражданским и налоговым законодательством, Поставщик заверяет Покупателя и гарантирует следующее:</p>
<ul>
  <li>Поставщиком уплачиваются все налоги и сборы в соответствии с действующим законодательством Российской Федерации, а также им ведется и своевременно подается в налоговые и иные государственные органы налоговая, статистическая и иная государственная отчетность в соответствии с действующим законодательством Российской Федерации;</li>
  <li>все операции Поставщика по покупке товара у своих поставщиков, продаже товара Покупателю полностью отражены в первичной документации Поставщика, в бухгалтерской, налоговой, статистической и любой иной отчетности, обязанность по ведению которой возлагается на Поставщика;</li>
  <li>Поставщик гарантирует и обязуется отражать в налоговой отчетности НДС, уплаченный покупателем Поставщику в составе цены товара;</li>
  <li>Поставщик предоставит покупателю полностью соответствующие действующему законодательству Российской Федерации первичные документы, которыми оформляется продажа товара по договору (включая, но не ограничиваясь счета-фактуры, товарные накладные формы ТОРГ-12 либо УПД, товарно-транспортные накладные, квитанции формы ЗПП-13, спецификации, акты приема-передачи и т. д.);</li>
  <li>Товар, поставляемый по договору, принадлежит Поставщику на праве собственности. В случае если Поставщик не является собственником товара, то Поставщик, как агент (комиссионер) имеет все необходимые в соответствии с действующим законодательством полномочия для заключения договора и поставки Товара и гарантирует наличие документов соответствующей отчетности. Товар и права на него не являются предметом спора, в отношении товара или прав на него не заключено каких-либо иных сделок и не имеется иных обременений (арест и др.), препятствующих надлежащему исполнению договора.</li>
</ul>
<p>9.2.4. Поставщик обязуется по первому требованию покупателя или налоговых органов (в том числе встречная налоговая проверка) предоставить надлежащим образом заверенные копии документов, относящихся к поставке товара по договору, и подтверждающих гарантии и заверения, указанные в договоре, в срок, не превышающий 5 (пяти) рабочих дней с момента получения соответствующего запроса от покупателя или налогового органа. Поставщик обязуется возместить покупателю убытки, понесенные вследствие нарушения Поставщиком указанных в договоре гарантий и заверений и/или допущенных Поставщиком нарушений (в том числе налогового законодательства), отраженных в решениях налоговых органов, в следующем размере:</p>
<ul>
  <li>сумм, уплаченных покупателем в бюджет на основании решений (требований) налоговых органов о доначислении НДС (в том числе решений об отказе в применении налоговых вычетов), который был уплачен Поставщику в составе цены товара либо решений об уплате этого НДС покупателем в бюджет, решений (требований) об уплате пеней и штрафов на указанный размер доначисленного НДС;</li>
  <li>сумм, возмещенных покупателем иным лицам, прямо или косвенно приобретшим товар у покупателя, уплаченных ими в бюджет на основании соответствующих решений (требований) налоговых органов (о доначислении НДС, об уплате НДС в бюджет, об уплате пеней и штрафов на размер доначисленного НДС).</li>
</ul>
<p>9.3. Поставщик, нарушивший изложенные в настоящем разделе Договора гарантии и заверения, возмещает покупателю, помимо означенных сумм, все убытки, вызванные таким нарушением.</p>
<p>9.3.1. Поставщик обязуется компенсировать покупателю все понесенные по его вине убытки (в том числе доначисленный НДС, штраф, пеня и т. д.) в 5-дневный срок с момента получения от покупателя соответствующего требования.</p>
<p>9.4. Поставщик по запросу Покупателя обязуется предоставлять Покупателю:</p>
<ul>
  <li>Заверенную копию декларации по НДС до раздела 3 с отметкой налогового органа о принятии;</li>
  <li>Справку об отсутствии задолженности по налогам, выданную налоговым органом;</li>
  <li>Книгу продаж в отношении Покупателя, подписанную руководителем поставщика.</li>
</ul>

<h4 style="text-align: center; font-weight: bold; margin: 14px 0 6px;">10. Заключительные положения</h4>
<p>10.1. Ни одна Сторона не имеет права передать третьему лицу права и обязанности по настоящему Договору без письменного согласия другой Стороны.</p>
<p>10.2. По всем претензиям и искам третьих лиц относительно качества и количества Товара, проданного Покупателю, ответственность несёт Покупатель.</p>
<p>10.3. Уплата штрафов не освобождает Стороны от полного исполнения взятых на себя по настоящему Договору обязательств.</p>
<p>10.4. Настоящий Договор считается заключенным с момента его подписания сторонами и действует до {{ valid_until }}.</p>
<p>10.5. В случае если до истечения срока действия настоящего договора ни от одной из сторон не поступит уведомления о прекращении договора, то договор автоматически продлевается на следующий календарный год. Количество пролонгаций сторонами не ограничивается.</p>
<p>10.6. Настоящий договор может быть досрочно расторгнут по соглашению Сторон, либо по требованию одной из Сторон в порядке и на основании, предусмотренном действующим законодательством Российской Федерации.</p>
<p>10.7. При прекращении срока действия настоящего Договора или досрочном расторжении настоящего Договора стороны не освобождаются от обязательств, принятых ими по настоящему Договору до момента его прекращения (расторжения).</p>
<p>10.8. Любые изменения и дополнения к настоящему Договору действительны при условии, если они совершены в письменной форме и подписаны Сторонами.</p>
<p>10.9. Документы, полученные посредством факсимильной связи или электронной почты, имеют полную юридическую силу и приравниваются к оригиналам до момента получения Сторонами оригинальных экземпляров соответствующих документов.</p>
<p>10.10. Во всём ином, что не предусмотрено настоящим договором, стороны руководствуются действующим законодательством Российской Федерации.</p>
<p>10.11. Настоящий Договор составлен в двух экземплярах, имеющих одинаковую юридическую силу, по одному для каждой из Сторон.</p>
<p>10.12. Об изменении реквизитов Стороны обязуются извещать друг друга в течение 5-ти дней.</p>

<h4 style="text-align: center; font-weight: bold; margin: 18px 0 10px;">11. Адреса, реквизиты и подписи Сторон</h4>
<table class="contract-parties-table" style="width: 100%; border-collapse: collapse; table-layout: fixed;">
  <tr>
    <th style="width: 50%; text-align: center; font-weight: bold; border: 1px solid #000; padding: 6px;">ПОСТАВЩИК</th>
    <th style="width: 50%; text-align: center; font-weight: bold; border: 1px solid #000; padding: 6px;">ПОКУПАТЕЛЬ</th>
  </tr>
  <tr>
    <td style="vertical-align: top; border: 1px solid #000; padding: 8px 10px;">{{ supplier_requisites_block }}</td>
    <td style="vertical-align: top; border: 1px solid #000; padding: 8px 10px;">{{ buyer_requisites_block }}</td>
  </tr>
</table>
"""


DEFAULT_SPECIFICATION_HTML = """<p style="text-align: right; margin-bottom: 10px;">Приложение № 1 к договору поставки Товара № {{ contract_number }} от {{ contract_date }}</p>

<h4 style="text-align: center; font-weight: bold; font-size: 12pt; margin: 10px 0 12px;">Спецификация № {{ specification_number }}</h4>

<table class="contract-meta-table" style="width: 100%; border-collapse: collapse; margin-bottom: 14px;">
  <tr>
    <td style="text-align: left; border: none; padding: 0;">{{ contract_city }}</td>
    <td style="text-align: right; border: none; padding: 0;">{{ contract_date }}</td>
  </tr>
</table>

<p>1. Поставщик обязуется поставить Покупателю следующий Товар по следующим ценам:</p>

{{ specification_table }}

<p style="margin-top: 12px;">2. Общая стоимость Товара по настоящей спецификации составляет: <strong>{{ total_amount }} руб. ({{ total_amount_words }})</strong>.</p>
<p>3. Место отгрузки/поставки: {{ shipment_address }}.</p>
<p>4. Настоящая спецификация является неотъемлемой частью настоящего Договора и вступает в силу с момента его подписания.</p>

<table class="contract-parties-table" style="width: 100%; border-collapse: collapse; table-layout: fixed; margin-top: 16px;">
  <tr>
    <th style="width: 50%; text-align: center; font-weight: bold; border: 1px solid #000; padding: 6px;">ПОСТАВЩИК</th>
    <th style="width: 50%; text-align: center; font-weight: bold; border: 1px solid #000; padding: 6px;">ПОКУПАТЕЛЬ</th>
  </tr>
  <tr>
    <td style="vertical-align: top; border: 1px solid #000; padding: 8px 10px;">{{ supplier_requisites_block }}</td>
    <td style="vertical-align: top; border: 1px solid #000; padding: 8px 10px;">{{ buyer_requisites_block }}</td>
  </tr>
</table>
"""


TRUSTED_HTML_KEYS = {
    "specification_table",
    "supplier_requisites_block",
    "buyer_requisites_block",
}


def build_requisites_html(
    name,
    legal_address="",
    actual_address="",
    inn="",
    kpp="",
    ogrn="",
    account="",
    corr_account="",
    bik="",
    bank="",
    phone="",
    email="",
    signatory="",
):
    lines = []
    if name:
        lines.append(f"<strong>{html.escape(name)}</strong>")
    else:
        lines.append("_______________________________")

    if legal_address:
        lines.append(f"Юр. адрес: {html.escape(legal_address)}")
    if actual_address:
        lines.append(f"Факт. адрес: {html.escape(actual_address)}")

    tax_parts = []
    if inn:
        tax_parts.append(f"ИНН {html.escape(inn)}")
    if kpp:
        tax_parts.append(f"КПП {html.escape(kpp)}")
    if ogrn:
        tax_parts.append(f"ОГРН {html.escape(ogrn)}")
    if tax_parts:
        lines.append(" / ".join(tax_parts))

    if account:
        lines.append(f"р/сч {html.escape(account)}")
    if corr_account:
        lines.append(f"к/сч {html.escape(corr_account)}")
    if bik:
        lines.append(f"БИК {html.escape(bik)}")
    if bank:
        lines.append(html.escape(bank))
    if phone:
        lines.append(f"т. {html.escape(phone)}")
    if email:
        lines.append(f"E-mail: {html.escape(email)}")

    sig_name = html.escape(signatory) if signatory else "________________"
    lines.append(
        '<div style="margin-top: 22px;">'
        f'_______________________ / {sig_name} /<br>'
        '<span style="display: inline-block; padding-left: 55px; font-size: 9pt;">м.п.</span>'
        '</div>'
    )
    return "<br>".join(lines)


def build_specification_table_html(items, total_amount):
    rows_html = []
    if items:
        for idx, item in enumerate(items, start=1):
            title = html.escape(str(item.get("title", "")))
            qty = format_qty(item.get("quantity", 0))
            unit = html.escape(str(item.get("unit", "шт.")))
            price = format_money(item.get("price", 0))
            row_total = format_money(item.get("total", 0))
            rows_html.append(
                "<tr>"
                f'<td style="border: 1px solid #000; padding: 5px 6px; text-align: center;">{idx}</td>'
                f'<td style="border: 1px solid #000; padding: 5px 6px; text-align: left;">{title}</td>'
                f'<td style="border: 1px solid #000; padding: 5px 6px; text-align: right;">{qty}</td>'
                f'<td style="border: 1px solid #000; padding: 5px 6px; text-align: center;">{unit}</td>'
                f'<td style="border: 1px solid #000; padding: 5px 6px; text-align: right;">{price}</td>'
                f'<td style="border: 1px solid #000; padding: 5px 6px; text-align: right;">{row_total}</td>'
                "</tr>"
            )
    else:
        rows_html.append(
            "<tr>"
            '<td style="border: 1px solid #000; padding: 10px 6px; text-align: center;">1</td>'
            '<td style="border: 1px solid #000; padding: 10px 6px; color: #64748b;">(Позиции не добавлены)</td>'
            '<td style="border: 1px solid #000; padding: 10px 6px;"></td>'
            '<td style="border: 1px solid #000; padding: 10px 6px;"></td>'
            '<td style="border: 1px solid #000; padding: 10px 6px;"></td>'
            '<td style="border: 1px solid #000; padding: 10px 6px;"></td>'
            "</tr>"
        )

    total_fmt = format_money(total_amount)
    return (
        '<table class="contract-spec-table" style="width: 100%; border-collapse: collapse; margin: 10px 0;">'
        "<thead>"
        "<tr>"
        '<th style="border: 1px solid #000; padding: 6px; text-align: center; width: 6%;">№</th>'
        '<th style="border: 1px solid #000; padding: 6px; text-align: center; width: 44%;">Наименование Товара</th>'
        '<th style="border: 1px solid #000; padding: 6px; text-align: center; width: 11%;">Кол-во</th>'
        '<th style="border: 1px solid #000; padding: 6px; text-align: center; width: 9%;">Ед.</th>'
        '<th style="border: 1px solid #000; padding: 6px; text-align: center; width: 14%;">Цена, руб.</th>'
        '<th style="border: 1px solid #000; padding: 6px; text-align: center; width: 16%;">Сумма, руб.</th>'
        "</tr>"
        "</thead>"
        "<tbody>"
        + "".join(rows_html)
        + "<tr>"
        '<td colspan="5" style="border: 1px solid #000; padding: 6px; text-align: right; font-weight: bold;">ИТОГО</td>'
        f'<td style="border: 1px solid #000; padding: 6px; text-align: right; font-weight: bold;">{total_fmt}</td>'
        "</tr>"
        "</tbody>"
        "</table>"
    )


def build_contract_context(contract):
    """Формирует словарь всех подстановок для договора поставки и спецификации."""
    items_list = []
    for it in contract.items.all().order_by("sort_order", "id"):
        items_list.append({
            "title": it.title,
            "quantity": it.quantity,
            "unit": it.unit,
            "price": it.price,
            "total": it.total,
        })

    total_amount = sum((it["total"] for it in items_list), Decimal("0.00"))
    total_amount_words = amount_in_words(total_amount)

    supplier_short = contract.supplier_short_name or contract.supplier_full_name
    supplier_req_html = build_requisites_html(
        name=supplier_short,
        legal_address=contract.supplier_legal_address,
        actual_address=contract.supplier_actual_address,
        inn=contract.supplier_inn,
        ogrn=contract.supplier_ogrn,
        account=contract.supplier_account,
        corr_account=contract.supplier_corr_account,
        bik=contract.supplier_bik,
        bank=contract.supplier_bank,
        phone=contract.supplier_phone,
        signatory=contract.supplier_signatory,
    )

    buyer_req_html = build_requisites_html(
        name=contract.buyer_name,
        legal_address=contract.buyer_legal_address,
        actual_address=contract.buyer_actual_address,
        inn=contract.buyer_inn,
        kpp=contract.buyer_kpp,
        ogrn=contract.buyer_ogrn,
        account=contract.buyer_account_number,
        corr_account=contract.buyer_corr_account,
        bik=contract.buyer_bik,
        bank=contract.buyer_bank_name,
        phone=contract.buyer_phone,
        email=contract.buyer_email,
        signatory=contract.buyer_signatory,
    )

    spec_table_html = build_specification_table_html(items_list, total_amount)

    return {
        "contract_number": contract.contract_number or "___",
        "contract_date": format_russian_date(contract.contract_date),
        "contract_city": contract.city or "г. Омск",
        "valid_until": contract.valid_until or "« 31 » декабря 2026 года",
        "specification_number": str(contract.specification_number or 1),
        "shipment_address": contract.shipment_address or contract.supplier_actual_address or "г. Омск, ул. Зелёная, д. 16",
        # Supplier
        "supplier_full_name": contract.supplier_full_name or "Индивидуальный предприниматель Нахшкарян Ашот Лерникович",
        "supplier_short_name": supplier_short or "ИП Нахшкарян Ашот Лерникович",
        "supplier_representative": contract.supplier_representative or "Нахшкарян Ашота Лерниковича",
        "supplier_basis": contract.supplier_basis or "Свидетельства ЦН №75259 от 10.05.2001 г.",
        "supplier_legal_address": contract.supplier_legal_address or "",
        "supplier_actual_address": contract.supplier_actual_address or "",
        "supplier_inn": contract.supplier_inn or "",
        "supplier_ogrn": contract.supplier_ogrn or "",
        "supplier_account": contract.supplier_account or "",
        "supplier_corr_account": contract.supplier_corr_account or "",
        "supplier_bik": contract.supplier_bik or "",
        "supplier_bank": contract.supplier_bank or "",
        "supplier_phone": contract.supplier_phone or "",
        "supplier_signatory": contract.supplier_signatory or "А. Л. Нахшкарян",
        "supplier_requisites_block": supplier_req_html,
        # Buyer
        "buyer_name": contract.buyer_name or "_____________________________",
        "buyer_representative": contract.buyer_representative or "_____________________________",
        "buyer_basis": contract.buyer_basis or "_________________",
        "buyer_legal_address": contract.buyer_legal_address or "",
        "buyer_actual_address": contract.buyer_actual_address or "",
        "buyer_inn": contract.buyer_inn or "",
        "buyer_kpp": contract.buyer_kpp or "",
        "buyer_ogrn": contract.buyer_ogrn or "",
        "buyer_account": contract.buyer_account_number or "",
        "buyer_corr_account": contract.buyer_corr_account or "",
        "buyer_bik": contract.buyer_bik or "",
        "buyer_bank": contract.buyer_bank_name or "",
        "buyer_phone": contract.buyer_phone or "",
        "buyer_email": contract.buyer_email or "",
        "buyer_signatory": contract.buyer_signatory or "________________",
        "buyer_requisites_block": buyer_req_html,
        # Specification
        "specification_table": spec_table_html,
        "total_amount": format_money(total_amount),
        "total_amount_words": total_amount_words,
    }


PLACEHOLDER_RE = re.compile(r"\{\{\s*([a-zA-Z0-9_]+)\s*\}\}")


def render_placeholders(template_html, context):
    """Безопасно подставляет переменные {{ var }} в HTML-шаблон договора."""
    if not template_html:
        return ""

    def _replace(match):
        key = match.group(1)
        if key not in context:
            return match.group(0)
        val = str(context[key])
        if key in TRUSTED_HTML_KEYS:
            return val
        return html.escape(val)

    return PLACEHOLDER_RE.sub(_replace, template_html)


def render_contract_parts(contract):
    """Возвращает (body_html, specification_html, context) с подставленными данными."""
    context = build_contract_context(contract)
    raw_body = contract.custom_body_html or (
        contract.template.body_html if contract.template else DEFAULT_CONTRACT_BODY_HTML
    )
    raw_spec = contract.custom_specification_html or (
        contract.template.specification_html if contract.template else DEFAULT_SPECIFICATION_HTML
    )
    return (
        render_placeholders(raw_body, context),
        render_placeholders(raw_spec, context),
        context,
    )


def build_word_doc_html(contract):
    """Генерирует Word-совместимый HTML-документ (.doc) для скачивания и редактирования в MS Word."""
    body_html, spec_html, _ = render_contract_parts(contract)
    title = html.escape(f"Договор поставки № {contract.contract_number or contract.id}")
    return f"""<html xmlns:o="urn:schemas-microsoft-com:office:office"
xmlns:w="urn:schemas-microsoft-com:office:word"
xmlns="http://www.w3.org/TR/REC-html40">
<head>
<meta charset="utf-8">
<title>{title}</title>
<!--[if gte mso 9]>
<xml>
  <w:WordDocument>
    <w:View>Print</w:View>
    <w:Zoom>100</w:Zoom>
    <w:DoNotOptimizeForBrowser/>
  </w:WordDocument>
</xml>
<![endif]-->
<style>
  @page Section1 {{
    size: 21.0cm 29.7cm;
    margin: 1.5cm 1.5cm 1.5cm 2.0cm;
    mso-header-margin: 1.0cm;
    mso-footer-margin: 1.0cm;
  }}
  div.Section1 {{ page: Section1; }}
  body {{
    font-family: "Times New Roman", Times, serif;
    font-size: 10.5pt;
    line-height: 1.25;
    color: #000000;
  }}
  p {{
    margin: 0 0 5pt 0;
    text-align: justify;
  }}
  ul {{
    margin: 2pt 0 6pt 18pt;
    padding-left: 12pt;
  }}
  li {{
    margin-bottom: 2pt;
    text-align: justify;
  }}
  h4 {{
    font-size: 11pt;
    font-weight: bold;
    text-align: center;
    margin: 10pt 0 5pt 0;
  }}
  table {{
    border-collapse: collapse;
    font-size: 10pt;
  }}
</style>
</head>
<body>
<div class="Section1">
{body_html}
<br clear="all" style="page-break-before: always; mso-break-type: section-break;">
{spec_html}
</div>
</body>
</html>"""
