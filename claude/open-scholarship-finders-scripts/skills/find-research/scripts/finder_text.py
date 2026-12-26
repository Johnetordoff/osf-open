"""What the Finders say, in the six official UN languages. Copied beside finder_core.py by scripts/sync_finders.py.

Each English sentence is the key. The other languages follow in the order of LANGUAGES. Only the Finder's own
words are translated: titles, names, identifiers, links and field names of a record stay as the source wrote them.
The translations were drafted with AI and have not been reviewed by native speakers. Corrections are welcome:
https://github.com/Johnetordoff/osf-open/issues
"""
import os
from contextvars import ContextVar

LANGUAGES = ("en", "ar", "zh", "fr", "ru", "es")
RIGHT_TO_LEFT = ("ar",)
# A person's lasting choice, such as "fr" or "zh-Hans". A request can still name another language.
_kept = os.environ.get("OPEN_SCHOLARSHIP_LANGUAGE", "")[:2].lower()
DEFAULT = _kept if _kept in LANGUAGES else "en"
_chosen = ContextVar("language", default="en")  # Each request is its own task, so answers never mix languages.

TEXT = {
    # Inputs
    "Supply a JSON object of tool arguments.": (
        "قدّم كائن JSON يضم وسائط الأداة.", "请以 JSON 对象提供工具参数。", "Fournissez un objet JSON avec les arguments de l’outil.",
        "Передайте аргументы инструмента в виде объекта JSON.", "Proporciona un objeto JSON con los argumentos de la herramienta."),
    "Missing {name}.": ("ينقص {name}.", "缺少 {name}。", "{name} manque.", "Не указано: {name}.", "Falta {name}."),
    "Unrecognized argument. Use only the listed tool inputs.": (
        "وسيط غير معروف. استخدم مدخلات الأداة المذكورة فقط.", "无法识别的参数。请仅使用列出的工具输入。",
        "Argument inconnu. Utilisez uniquement les entrées indiquées pour l’outil.",
        "Неизвестный аргумент. Используйте только перечисленные входные данные инструмента.",
        "Argumento no reconocido. Usa solo las entradas indicadas de la herramienta."),
    "Choose {name} from {values}.": (
        "اختر {name} من بين: {values}.", "{name} 的可选值：{values}。", "Choisissez {name} parmi : {values}.",
        "Выберите {name} из списка: {values}.", "Elige {name} entre: {values}."),
    "{name} must be an integer between {low} and {high}.": (
        "يجب أن يكون {name} عددًا صحيحًا من {low} إلى {high}.", "{name} 必须是 {low} 到 {high} 之间的整数。",
        "{name} doit être un entier compris entre {low} et {high}.", "{name} должно быть целым числом от {low} до {high}.",
        "{name} debe ser un entero entre {low} y {high}."),
    "{name} must be true or false.": (
        "يجب أن تكون قيمة {name} إما true أو false.", "{name} 必须是 true 或 false。", "{name} doit valoir true ou false.",
        "{name} должно иметь значение true или false.", "{name} debe ser true o false."),
    "Provide a valid {name} on one line.": (
        "أدخل قيمة صالحة لـ {name} في سطر واحد.", "请在一行内提供有效的 {name}。", "Indiquez une valeur valide pour {name}, sur une seule ligne.",
        "Укажите допустимое значение {name} в одной строке.", "Indica un valor válido de {name} en una sola línea."),
    # Errors
    "Could not connect to the repository. Check service availability and try later.": (
        "تعذّر الاتصال بالمستودع. تحقّق من توفّر الخدمة وحاول لاحقًا.",
        "无法连接到存储库。请检查服务是否可用，稍后再试。",
        "Impossible de se connecter à l’entrepôt. Vérifiez que le service est disponible et réessayez plus tard.",
        "Не удалось подключиться к репозиторию. Проверьте, доступен ли сервис, и повторите попытку позже.",
        "No se pudo conectar con el repositorio. Comprueba si el servicio está disponible e inténtalo más tarde."),
    "The repository redirected the lookup, often a sign of maintenance. No redirect was followed. "
    "Check the repository website and try later.": (
        "أعاد المستودع توجيه الطلب، وهذا يشير غالبًا إلى أعمال صيانة. لم تُتبَع إعادة التوجيه. راجع موقع المستودع وحاول لاحقًا.",
        "存储库重定向了此次查询，这通常表示正在维护。未跟随重定向。请查看存储库网站，稍后再试。",
        "L’entrepôt a redirigé la requête, ce qui indique souvent une maintenance. La redirection n’a pas été suivie. "
        "Consultez le site de l’entrepôt et réessayez plus tard.",
        "Репозиторий перенаправил запрос, что часто означает технические работы. Переход по перенаправлению не выполнялся. "
        "Проверьте сайт репозитория и повторите попытку позже.",
        "El repositorio redirigió la consulta, lo que suele indicar tareas de mantenimiento. No se siguió la redirección. "
        "Consulta el sitio del repositorio e inténtalo más tarde."),
    "The repository search is not available right now. This is not an empty result. "
    "Check the repository website and try later.": (
        "البحث في المستودع غير متاح حاليًا. هذا لا يعني عدم وجود نتائج. راجع موقع المستودع وحاول لاحقًا.",
        "存储库搜索目前不可用。这并不表示没有结果。请查看存储库网站，稍后再试。",
        "La recherche de l’entrepôt n’est pas disponible pour le moment. Cela ne signifie pas qu’il n’y a aucun résultat. "
        "Consultez le site de l’entrepôt et réessayez plus tard.",
        "Поиск в репозитории сейчас недоступен. Это не означает, что результатов нет. "
        "Проверьте сайт репозитория и повторите попытку позже.",
        "La búsqueda del repositorio no está disponible en este momento. Esto no significa que no haya resultados. "
        "Consulta el sitio del repositorio e inténtalo más tarde."),
    "The repository did not return readable JSON. Try later.": (
        "لم يُرجع المستودع بيانات JSON قابلة للقراءة. حاول لاحقًا.",
        "存储库未返回可读取的 JSON。请稍后再试。",
        "L’entrepôt n’a pas renvoyé de JSON lisible. Réessayez plus tard.",
        "Репозиторий не вернул читаемый JSON. Повторите попытку позже.",
        "El repositorio no devolvió un JSON legible. Inténtalo más tarde."),
    "Repository requests are temporarily limited. Stop here and wait for the provider cooldown before another lookup.": (
        "الطلبات إلى المستودع محدودة مؤقتًا. توقّف هنا وانتظر انتهاء فترة التهدئة لدى المزوّد قبل إجراء بحث آخر.",
        "对存储库的请求暂时受限。请在此停止，等提供方的冷却时间结束后再查询。",
        "Les requêtes vers l’entrepôt sont temporairement limitées. Arrêtez-vous ici et attendez la fin du délai imposé "
        "par le fournisseur avant toute nouvelle requête.",
        "Запросы к репозиторию временно ограничены. Остановитесь и дождитесь окончания паузы, установленной поставщиком, "
        "прежде чем отправлять новый запрос.",
        "Las solicitudes al repositorio están limitadas temporalmente. Detente aquí y espera a que termine la pausa del "
        "proveedor antes de hacer otra consulta."),
    "Use public keywords without credentials, email addresses or URLs. Use the record tool for identifiers.": (
        "استخدم كلمات مفتاحية عامة من دون بيانات اعتماد أو عناوين بريد إلكتروني أو روابط. استخدم أداة السجلّ للمعرّفات.",
        "请使用公开关键词，不要包含凭据、电子邮件地址或网址。查询标识符请使用记录工具。",
        "Utilisez des mots-clés publics, sans identifiants de connexion, adresses e-mail ni URL. "
        "Pour un identifiant de notice, utilisez l’outil de consultation.",
        "Используйте общедоступные ключевые слова без учётных данных, адресов электронной почты и ссылок. "
        "Для идентификаторов используйте инструмент просмотра записи.",
        "Usa palabras clave públicas, sin credenciales, direcciones de correo electrónico ni URL. "
        "Para identificadores, usa la herramienta de registro."),
    "Use public text in editable draft fields only. Remove credentials, signed links and email addresses. "
    "Keep the original DOI, access and license.": (
        "أدخل نصًا عامًا في حقول المسودة القابلة للتحرير فقط. أزل بيانات الاعتماد والروابط الموقّعة وعناوين البريد الإلكتروني. "
        "أبقِ معرّف DOI الأصلي وشروط الوصول والترخيص كما هي.",
        "只能在可编辑的草稿字段中填写公开文本。请删除凭据、签名链接和电子邮件地址。保留原始 DOI、访问权限和许可。",
        "N’utilisez que du texte public, dans les champs modifiables du brouillon. Retirez les identifiants de connexion, les "
        "liens signés et les adresses e-mail. Conservez le DOI, l’accès et la licence d’origine.",
        "Вводите только общедоступный текст и только в редактируемые поля черновика. Удалите учётные данные, подписанные ссылки "
        "и адреса электронной почты. Сохраните исходные DOI, условия доступа и лицензию.",
        "Usa solo texto público y solo en los campos editables del borrador. Quita credenciales, enlaces firmados y direcciones "
        "de correo electrónico. Conserva el DOI, el acceso y la licencia originales."),
    "Use public keywords, a limit of 1–10 and page 1–25 for search; id for lookup; id and optional json, apa, bibtex or ris "
    "format for citation; first and second for comparison; id and allowed changes for a local draft preview.": (
        "للبحث: كلمات مفتاحية عامة مع limit من 1 إلى 10 وpage من 1 إلى 25. للاطّلاع على سجلّ: id. للاستشهاد: id مع صيغة اختيارية "
        "json أو apa أو bibtex أو ris. للمقارنة: first وsecond. لمعاينة مسودة محلية: id والتغييرات المسموح بها.",
        "搜索：公开关键词，limit 为 1–10，page 为 1–25。查看记录：id。引用：id，可选格式 json、apa、bibtex 或 ris。"
        "比较：first 和 second。预览本地草稿：id 和允许的更改。",
        "Recherche : mots-clés publics, limit de 1 à 10 et page de 1 à 25. Consultation : id. Citation : id et, au choix, le format "
        "json, apa, bibtex ou ris. Comparaison : first et second. Aperçu d’un brouillon local : id et modifications autorisées.",
        "Поиск: общедоступные ключевые слова, limit от 1 до 10 и page от 1 до 25. Просмотр записи: id. Цитирование: id и, при "
        "желании, формат json, apa, bibtex или ris. Сравнение: first и second. Просмотр локального черновика: id и допустимые изменения.",
        "Búsqueda: palabras clave públicas, limit de 1 a 10 y page de 1 a 25. Consulta: id. Cita: id y, si quieres, el formato json, "
        "apa, bibtex o ris. Comparación: first y second. Vista previa de un borrador local: id y los cambios permitidos."),
    "Use public keywords, a limit of 1–10 and page 1–25 for search, or one exact id for lookup.": (
        "للبحث: كلمات مفتاحية عامة مع limit من 1 إلى 10 وpage من 1 إلى 25. للاطّلاع على سجلّ: معرّف id واحد دقيق.",
        "搜索：公开关键词，limit 为 1–10，page 为 1–25。查看记录：一个准确的 id。",
        "Recherche : mots-clés publics, limit de 1 à 10 et page de 1 à 25. Consultation : un id exact.",
        "Поиск: общедоступные ключевые слова, limit от 1 до 10 и page от 1 до 25. Просмотр записи: один точный id.",
        "Búsqueda: palabras clave públicas, limit de 1 a 10 y page de 1 a 25. Consulta: un id exacto."),
    "A public record could not be confirmed. Check its identifier and publication status in {name}.": (
        "تعذّر تأكيد وجود سجلّ عام. تحقّق من معرّفه وحالة نشره في {name}.",
        "无法确认公开记录。请在 {name} 中核对其标识符和发布状态。",
        "Impossible de confirmer une notice publique. Vérifiez son identifiant et son état de publication dans {name}.",
        "Не удалось подтвердить общедоступную запись. Проверьте её идентификатор и статус публикации в {name}.",
        "No se pudo confirmar un registro público. Comprueba su identificador y su estado de publicación en {name}."),
    "The repository response could not be verified. Check the original record before citing.": (
        "تعذّر التحقّق من ردّ المستودع. راجع السجلّ الأصلي قبل الاستشهاد به.",
        "无法核实存储库的响应。引用前请查看原始记录。",
        "La réponse de l’entrepôt n’a pas pu être vérifiée. Consultez la notice d’origine avant de citer.",
        "Не удалось проверить ответ репозитория. Перед цитированием сверьтесь с исходной записью.",
        "No se pudo verificar la respuesta del repositorio. Consulta el registro original antes de citar."),
    "Record metadata exceeds the safe size limit. Open the record on the repository.": (
        "تتجاوز البيانات الوصفية للسجلّ الحدّ الآمن للحجم. افتح السجلّ في موقع المستودع.",
        "记录的元数据超出安全大小限制。请在存储库中打开该记录。",
        "Les métadonnées de la notice dépassent la taille maximale autorisée. Ouvrez la notice sur le site de l’entrepôt.",
        "Метаданные записи превышают безопасный размер. Откройте запись на сайте репозитория.",
        "Los metadatos del registro superan el tamaño máximo seguro. Abre el registro en el repositorio."),
    "Repository returned HTTP {status}. Check the lookup before trying later.": (
        "أرجع المستودع الرمز HTTP {status}. راجع الطلب قبل المحاولة لاحقًا.",
        "存储库返回 HTTP {status}。请检查查询内容，稍后再试。",
        "L’entrepôt a renvoyé HTTP {status}. Vérifiez la requête avant de réessayer plus tard.",
        "Репозиторий вернул HTTP {status}. Проверьте запрос, прежде чем повторить попытку позже.",
        "El repositorio devolvió HTTP {status}. Revisa la consulta antes de intentarlo más tarde."),
    "Unexpected metadata. No record was confirmed.": (
        "بيانات وصفية غير متوقعة. لم يُؤكَّد أي سجلّ.",
        "元数据异常。未确认任何记录。",
        "Métadonnées inattendues. Aucune notice n’a été confirmée.",
        "Неожиданные метаданные. Ни одна запись не подтверждена.",
        "Metadatos inesperados. No se confirmó ningún registro."),
    # Warnings
    "Missing title.": ("العنوان غير مذكور.", "缺少标题。", "Titre manquant.", "Название не указано.", "Falta el título."),
    "Missing publicationDate.": ("تاريخ النشر غير مذكور.", "缺少发布日期。", "Date de publication manquante.",
                                 "Дата публикации не указана.", "Falta la fecha de publicación."),
    "Missing year.": ("السنة غير مذكورة.", "缺少年份。", "Année manquante.", "Год не указан.", "Falta el año."),
    "Missing version.": ("الإصدار غير مذكور.", "缺少版本。", "Version manquante.", "Версия не указана.", "Falta la versión."),
    "Missing doi.": ("معرّف DOI غير مذكور.", "缺少 DOI。", "DOI manquant.", "DOI не указан.", "Falta el DOI."),
    "Missing url.": ("الرابط غير مذكور.", "缺少链接。", "Lien manquant.", "Ссылка не указана.", "Falta el enlace."),
    "Missing publisher.": ("الناشر غير مذكور.", "缺少出版者。", "Éditeur manquant.", "Издатель не указан.",
                           "Falta la entidad editora."),
    "Creator information is missing.": (
        "معلومات المؤلفين غير مذكورة.", "缺少创建者信息。", "Les informations sur les auteurs sont manquantes.",
        "Сведения об авторах отсутствуют.", "Falta la información de autoría."),
    "Creator list may be incomplete. Verify the source.": (
        "قد تكون قائمة المؤلفين غير مكتملة. راجع المصدر.", "创建者名单可能不完整。请核对来源。",
        "La liste des auteurs est peut-être incomplète. Vérifiez la source.",
        "Список авторов может быть неполным. Проверьте источник.",
        "La lista de autores puede estar incompleta. Verifica la fuente."),
    "License not reported. Check source reuse terms.": (
        "الترخيص غير مذكور. راجع شروط إعادة الاستخدام لدى المصدر.", "未注明许可。请查看来源的再利用条款。",
        "Licence non indiquée. Vérifiez les conditions de réutilisation à la source.",
        "Лицензия не указана. Проверьте условия повторного использования в источнике.",
        "Licencia no indicada. Consulta las condiciones de reutilización en la fuente."),
    "File list is partial.": ("قائمة الملفات جزئية.", "文件列表不完整。", "La liste des fichiers est partielle.",
                              "Список файлов неполный.", "La lista de archivos es parcial."),
    "The repository reports limited file access. Check the record before reusing files.": (
        "يشير المستودع إلى أن الوصول إلى الملفات محدود. راجع السجلّ قبل إعادة استخدام الملفات.",
        "存储库注明文件访问受限。再利用文件前请查看记录。",
        "L’entrepôt signale un accès limité aux fichiers. Consultez la notice avant de réutiliser des fichiers.",
        "Репозиторий сообщает об ограниченном доступе к файлам. Проверьте запись, прежде чем использовать файлы.",
        "El repositorio indica que el acceso a los archivos es limitado. Consulta el registro antes de reutilizarlos."),
    "At least one listed file has restricted access.": (
        "الوصول إلى ملف واحد على الأقل من الملفات المدرجة مقيّد.", "列出的文件中至少有一个访问受限。",
        "Au moins un des fichiers répertoriés est en accès restreint.",
        "Доступ как минимум к одному из перечисленных файлов ограничен.",
        "Al menos uno de los archivos de la lista tiene acceso restringido."),
    "Unverified results omitted from this page ({count}).": (
        "نتائج لم يُتحقَّق منها وحُذفت من هذه الصفحة ({count}).", "本页已略去未经核实的结果（{count}）。",
        "Résultats non vérifiés omis de cette page ({count}).", "Непроверенные результаты, не показанные на этой странице ({count}).",
        "Resultados sin verificar omitidos de esta página ({count})."),
    "BibTeX and RIS require a title and a complete list of creators. Verify missing or truncated metadata before exporting.": (
        "تتطلب صيغتا BibTeX وRIS عنوانًا وقائمة كاملة بالمؤلفين. تحقّق من البيانات الناقصة أو المقتطعة قبل التصدير.",
        "BibTeX 和 RIS 需要标题和完整的创建者名单。导出前请核对缺失或被截断的元数据。",
        "BibTeX et RIS exigent un titre et la liste complète des auteurs. Vérifiez les métadonnées manquantes ou tronquées "
        "avant l’export.",
        "Для BibTeX и RIS нужны название и полный список авторов. Проверьте отсутствующие или усечённые метаданные перед экспортом.",
        "BibTeX y RIS requieren un título y la lista completa de autores. Verifica los metadatos que falten o estén truncados "
        "antes de exportar."),
    "APA-style draft. Verify the reported names, publisher and formatting.": (
        "مسودة بأسلوب APA. تحقّق من الأسماء المذكورة والناشر والتنسيق.", "APA 格式草稿。请核对所列姓名、出版者和格式。",
        "Brouillon au style APA. Vérifiez les noms, l’éditeur et la mise en forme.",
        "Черновик в стиле APA. Проверьте указанные имена, издателя и оформление.",
        "Borrador en estilo APA. Verifica los nombres, la entidad editora y el formato."),
    "Unverified local draft. Check proposed changes against the original record.": (
        "مسودة محلية لم يُتحقَّق منها. قارن التغييرات المقترحة بالسجلّ الأصلي.", "未经核实的本地草稿。请将拟议更改与原始记录对照。",
        "Brouillon local non vérifié. Comparez les modifications proposées à la notice d’origine.",
        "Непроверенный локальный черновик. Сверьте предлагаемые изменения с исходной записью.",
        "Borrador local sin verificar. Compara los cambios propuestos con el registro original."),
    "Edits stay in this preview. The repository record is unchanged. Local notes are excluded from citation exports.": (
        "تبقى التعديلات في هذه المعاينة. لم يتغيّر السجلّ في المستودع. لا تُدرج الملاحظات المحلية عند تصدير الاستشهادات.",
        "编辑只保留在此预览中。存储库中的记录没有更改。导出引用时不包含本地备注。",
        "Les modifications restent dans cet aperçu. La notice de l’entrepôt est inchangée. Les notes locales sont exclues des "
        "citations exportées.",
        "Изменения остаются только в этом предварительном просмотре. Запись в репозитории не изменена. "
        "Локальные заметки не включаются в экспорт ссылок.",
        "Los cambios se quedan en esta vista previa. El registro del repositorio no cambia. Las notas locales no se incluyen al "
        "exportar citas."),
    # Limitations
    "Public metadata only. File contents, reuse permissions, and scientific claims were not independently verified.": (
        "بيانات وصفية عامة فقط. لم يُتحقَّق بشكل مستقل من محتوى الملفات أو أذونات إعادة الاستخدام أو النتائج العلمية.",
        "仅为公开元数据。文件内容、再利用许可和科学论断均未经独立核实。",
        "Métadonnées publiques uniquement. Le contenu des fichiers, les droits de réutilisation et les affirmations scientifiques "
        "n’ont pas été vérifiés de façon indépendante.",
        "Только общедоступные метаданные. Содержимое файлов, права на повторное использование и научные утверждения "
        "независимо не проверялись.",
        "Solo metadatos públicos. No se verificaron de forma independiente el contenido de los archivos, los permisos de "
        "reutilización ni las afirmaciones científicas."),
    "Use the exact source link and version. Check missing or partial fields before citing.": (
        "استخدم رابط المصدر والإصدار بدقّة. راجع الحقول الناقصة أو الجزئية قبل الاستشهاد.",
        "请使用准确的来源链接和版本。引用前请核对缺失或不完整的字段。",
        "Utilisez le lien et la version exacts de la source. Vérifiez les champs manquants ou partiels avant de citer.",
        "Используйте точную ссылку на источник и точную версию. Перед цитированием проверьте отсутствующие или неполные поля.",
        "Usa el enlace y la versión exactos de la fuente. Revisa los campos que falten o estén incompletos antes de citar."),
    "Only reported metadata is compared. Equal values are not proof of equivalent datasets, identical files or a shared "
    "version family.": (
        "تُقارَن البيانات الوصفية المذكورة فقط. تساوي القيم لا يثبت تكافؤ مجموعات البيانات أو تطابق الملفات أو انتماءها إلى سلسلة "
        "إصدارات واحدة.",
        "仅比较所报告的元数据。数值相同并不能证明数据集等同、文件一致或属于同一版本系列。",
        "Seules les métadonnées indiquées sont comparées. Des valeurs égales ne prouvent pas que les jeux de données sont "
        "équivalents, que les fichiers sont identiques ou qu’il s’agit de versions d’un même dépôt.",
        "Сравниваются только указанные метаданные. Совпадение значений не доказывает, что наборы данных равнозначны, файлы "
        "идентичны или версии относятся к одному ряду.",
        "Solo se comparan los metadatos indicados. Que los valores coincidan no prueba que los conjuntos de datos sean "
        "equivalentes, que los archivos sean idénticos ni que sean versiones de un mismo depósito."),
    "Missing values are unknown. Verify original records and version identifiers.": (
        "القيم الناقصة غير معروفة. راجع السجلات الأصلية ومعرّفات الإصدارات.", "缺失的值即为未知。请核对原始记录和版本标识符。",
        "Les valeurs manquantes sont inconnues. Vérifiez les notices d’origine et les identifiants de version.",
        "Отсутствующие значения неизвестны. Проверьте исходные записи и идентификаторы версий.",
        "Los valores que faltan son desconocidos. Verifica los registros originales y los identificadores de versión."),
    # What to use as an identifier
    "Use an NCT number such as {example} or its ClinicalTrials.gov link.": (
        "استخدم رقم NCT مثل {example} أو رابطه في ClinicalTrials.gov.", "请使用 NCT 编号（例如 {example}）或其 ClinicalTrials.gov 链接。",
        "Utilisez un numéro NCT tel que {example} ou son lien ClinicalTrials.gov.",
        "Используйте номер NCT, например {example}, или ссылку на него в ClinicalTrials.gov.",
        "Usa un número NCT, como {example}, o su enlace de ClinicalTrials.gov."),
    "A DOI or doi.org link for a record that lists {school}'s ROR ID.": (
        "معرّف DOI أو رابط doi.org لسجلّ يذكر معرّف ROR الخاص بـ {school}.", "列有 {school} 的 ROR ID 的记录的 DOI 或 doi.org 链接。",
        "Un DOI ou un lien doi.org d’une notice qui mentionne l’identifiant ROR de {school}.",
        "DOI или ссылка doi.org записи, в которой указан идентификатор ROR организации {school}.",
        "Un DOI o enlace doi.org de un registro que incluya el identificador ROR de {school}."),
    "A PANGAEA DOI or doi.org link. Only public DataCite metadata is available.": (
        "معرّف DOI من PANGAEA أو رابط doi.org. لا تتوفر إلا البيانات الوصفية العامة من DataCite.",
        "PANGAEA 的 DOI 或 doi.org 链接。仅提供 DataCite 的公开元数据。",
        "Un DOI PANGAEA ou un lien doi.org. Seules les métadonnées publiques de DataCite sont disponibles.",
        "DOI из PANGAEA или ссылка doi.org. Доступны только общедоступные метаданные DataCite.",
        "Un DOI de PANGAEA o un enlace doi.org. Solo están disponibles los metadatos públicos de DataCite."),
    "A Mendeley Data DOI or doi.org link, including its version suffix when present. Only public DataCite metadata is available.": (
        "معرّف DOI من Mendeley Data أو رابط doi.org، مع لاحقة الإصدار إن وُجدت. لا تتوفر إلا البيانات الوصفية العامة من DataCite.",
        "Mendeley Data 的 DOI 或 doi.org 链接，如有版本后缀请一并提供。仅提供 DataCite 的公开元数据。",
        "Un DOI Mendeley Data ou un lien doi.org, avec son suffixe de version s’il existe. Seules les métadonnées publiques de "
        "DataCite sont disponibles.",
        "DOI из Mendeley Data или ссылка doi.org с суффиксом версии, если он есть. Доступны только общедоступные метаданные DataCite.",
        "Un DOI de Mendeley Data o un enlace doi.org, con su sufijo de versión si lo tiene. Solo están disponibles los metadatos "
        "públicos de DataCite."),
    "A Dryad dataset DOI, with or without a doi: or https://doi.org/ prefix.": (
        "معرّف DOI لمجموعة بيانات في Dryad، مع البادئة doi: أو https://doi.org/ أو من دونها.",
        "Dryad 数据集的 DOI，可带或不带 doi: 或 https://doi.org/ 前缀。",
        "Le DOI d’un jeu de données Dryad, avec ou sans préfixe doi: ou https://doi.org/.",
        "DOI набора данных Dryad, с префиксом doi: или https://doi.org/ либо без него.",
        "El DOI de un conjunto de datos de Dryad, con o sin el prefijo doi: o https://doi.org/."),
    "A public Harvard Dataverse dataset DOI, with or without a doi: or https://doi.org/ prefix.": (
        "معرّف DOI لمجموعة بيانات عامة في Harvard Dataverse، مع البادئة doi: أو https://doi.org/ أو من دونها.",
        "Harvard Dataverse 公开数据集的 DOI，可带或不带 doi: 或 https://doi.org/ 前缀。",
        "Le DOI d’un jeu de données public de Harvard Dataverse, avec ou sans préfixe doi: ou https://doi.org/.",
        "DOI общедоступного набора данных Harvard Dataverse, с префиксом doi: или https://doi.org/ либо без него.",
        "El DOI de un conjunto de datos público de Harvard Dataverse, con o sin el prefijo doi: o https://doi.org/."),
    "Use the DOI of a dataset in the CHOP collection, with or without a doi: or https://doi.org/ prefix.": (
        "استخدم معرّف DOI لمجموعة بيانات ضمن مجموعة CHOP، مع البادئة doi: أو https://doi.org/ أو من دونها.",
        "请使用 CHOP 馆藏中数据集的 DOI，可带或不带 doi: 或 https://doi.org/ 前缀。",
        "Utilisez le DOI d’un jeu de données de la collection CHOP, avec ou sans préfixe doi: ou https://doi.org/.",
        "Используйте DOI набора данных из коллекции CHOP, с префиксом doi: или https://doi.org/ либо без него.",
        "Usa el DOI de un conjunto de datos de la colección CHOP, con o sin el prefijo doi: o https://doi.org/."),
    "Use an article ID, a .v version suffix, a Figshare DOI or an unambiguous article link.": (
        "استخدم رقم المادة، أو لاحقة الإصدار .v، أو معرّف DOI من Figshare، أو رابطًا واضحًا للمادة.",
        "请使用条目编号、.v 版本后缀、Figshare DOI 或明确的条目链接。",
        "Utilisez un numéro d’article, un suffixe de version .v, un DOI Figshare ou un lien d’article sans ambiguïté.",
        "Используйте номер материала, суффикс версии .v, DOI из Figshare или однозначную ссылку на материал.",
        "Usa el número de artículo, un sufijo de versión .v, un DOI de Figshare o un enlace inequívoco al artículo."),
    "Use the PubMed ID or PubMed link of an article with a Monell author affiliation.": (
        "استخدم معرّف PubMed أو رابط PubMed لمقالة ينتسب أحد مؤلفيها إلى Monell.",
        "请使用作者单位为 Monell 的文章的 PubMed ID 或 PubMed 链接。",
        "Utilisez l’identifiant PubMed ou le lien PubMed d’un article dont un auteur est affilié à Monell.",
        "Используйте PubMed ID или ссылку PubMed на статью, автор которой связан с Monell.",
        "Usa el ID de PubMed o el enlace de PubMed de un artículo con afiliación de autor en Monell."),
    "Use a GEO series accession such as GSE327032, or its GEO link.": (
        "استخدم رقم سلسلة في GEO مثل GSE327032، أو رابطها في GEO.", "请使用 GEO 系列编号（例如 GSE327032）或其 GEO 链接。",
        "Utilisez un numéro de série GEO tel que GSE327032, ou son lien GEO.",
        "Используйте номер серии GEO, например GSE327032, или её ссылку в GEO.",
        "Usa un número de serie de GEO, como GSE327032, o su enlace de GEO."),
    "Use a study ID such as asclc_msk_2024 or its cBioPortal study link.": (
        "استخدم معرّف دراسة مثل asclc_msk_2024 أو رابط الدراسة في cBioPortal.",
        "请使用研究 ID（例如 asclc_msk_2024）或其 cBioPortal 研究链接。",
        "Utilisez un identifiant d’étude tel que asclc_msk_2024 ou son lien cBioPortal.",
        "Используйте идентификатор исследования, например asclc_msk_2024, или ссылку на него в cBioPortal.",
        "Usa un ID de estudio, como asclc_msk_2024, o su enlace de cBioPortal."),
}


def choose(language=None):
    """Use this language for the rest of the current request, or the default where it names none that we have."""
    _chosen.set(language if isinstance(language, str) and language in LANGUAGES else DEFAULT)


def spoken():
    """The language of this answer, and its direction for whoever displays it."""
    language = _chosen.get()
    return {"language": language, "direction": "rtl" if language in RIGHT_TO_LEFT else "ltr"}


def say(text, **values):
    """The sentence in the chosen language, or in English where no translation exists."""
    language = _chosen.get()
    if language != "en" and text in TEXT:
        text = TEXT[text][LANGUAGES.index(language) - 1]
    for name, value in values.items():
        text = text.replace("{" + name + "}", str(value))
    return text
