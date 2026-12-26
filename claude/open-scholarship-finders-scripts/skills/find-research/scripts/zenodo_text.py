"""What only Finder for Zenodo says, in the languages of finder_text.py: Arabic, Chinese, French, Russian, Spanish.

The translations were drafted with AI and have not been reviewed by native speakers.
"""
TEXT = {
    # Errors
    "Use a numeric Zenodo record ID, a zenodo.org/records/ URL without parameters, or a 10.5281/zenodo.N DOI.": (
        "استخدم رقم سجل في Zenodo، أو رابط zenodo.org/records/ بلا معاملات، أو معرّف DOI بالشكل 10.5281/zenodo.N.",
        "请使用 Zenodo 记录编号、不带参数的 zenodo.org/records/ 网址，或 10.5281/zenodo.N 形式的 DOI。",
        "Utilisez un numéro de notice Zenodo, une adresse zenodo.org/records/ sans paramètres ou un DOI 10.5281/zenodo.N.",
        "Укажите номер записи Zenodo, адрес zenodo.org/records/ без параметров или DOI вида 10.5281/zenodo.N.",
        "Usa un número de registro de Zenodo, una dirección zenodo.org/records/ sin parámetros o un DOI 10.5281/zenodo.N."),
    "Zenodo rate limit reached. Wait at least {seconds} seconds before trying again.": (
        "بُلغ حدّ الطلبات في Zenodo. عدد الثواني التي يجب انتظارها على الأقل قبل المحاولة من جديد: {seconds}.",
        "已达到 Zenodo 的请求上限。请至少等待 {seconds} 秒后再试。",
        "La limite de requêtes de Zenodo est atteinte. Attendez au moins {seconds} secondes avant de réessayer.",
        "Достигнут предел запросов к Zenodo. Подождите не менее {seconds} с, прежде чем повторить попытку.",
        "Se alcanzó el límite de solicitudes de Zenodo. Espera al menos {seconds} segundos antes de volver a intentarlo."),
    "Zenodo returned a redirect. Use the numeric ID of a specific published version.": (
        "أعاد Zenodo توجيه الطلب. استخدم الرقم الخاص بإصدار منشور محدّد.",
        "Zenodo 返回了重定向。请使用某个已发布版本的数字编号。",
        "Zenodo a renvoyé une redirection. Utilisez le numéro d’une version publiée précise.",
        "Zenodo вернул перенаправление. Укажите номер конкретной опубликованной версии.",
        "Zenodo devolvió una redirección. Usa el número de una versión publicada concreta."),
    "Zenodo did not find a public record at that ID. Check the version number or use a published record link.": (
        "لم يجد Zenodo سجلًا عامًا بهذا الرقم. تحقّق من رقم الإصدار أو استخدم رابط سجل منشور.",
        "Zenodo 未找到该编号对应的公开记录。请核对版本编号，或使用已发布记录的链接。",
        "Zenodo n’a trouvé aucune notice publique à ce numéro. Vérifiez le numéro de version ou utilisez le lien d’une notice publiée.",
        "Zenodo не нашёл общедоступной записи с этим номером. Проверьте номер версии или используйте ссылку на опубликованную запись.",
        "Zenodo no encontró ningún registro público con ese número. Comprueba el número de versión o usa el enlace de un registro publicado."),
    "Zenodo rejected this request. Try simpler keywords or a specific record number.": (
        "رفض Zenodo هذا الطلب. جرّب كلمات مفتاحية أبسط أو رقم سجل محدّدًا.",
        "Zenodo 拒绝了此请求。请尝试更简单的关键词或具体的记录编号。",
        "Zenodo a rejeté cette requête. Essayez des mots-clés plus simples ou un numéro de notice précis.",
        "Zenodo отклонил этот запрос. Попробуйте более простые ключевые слова или номер конкретной записи.",
        "Zenodo rechazó esta solicitud. Prueba con palabras clave más sencillas o con un número de registro concreto."),
    "Zenodo denied access to the request. No private data was retrieved.": (
        "رفض Zenodo السماح بهذا الطلب. لم تُسترجع أي بيانات خاصة.",
        "Zenodo 拒绝了此请求的访问。未获取任何非公开数据。",
        "Zenodo a refusé l’accès à cette requête. Aucune donnée privée n’a été récupérée.",
        "Zenodo отказал в доступе по этому запросу. Закрытые данные не были получены.",
        "Zenodo denegó el acceso a esta solicitud. No se obtuvo ningún dato privado."),
    "Zenodo returned HTTP {status}. Try again later.": (
        "أجاب Zenodo بالرمز HTTP {status}. حاول لاحقًا.",
        "Zenodo 返回了 HTTP {status}。请稍后再试。",
        "Zenodo a répondu HTTP {status}. Réessayez plus tard.",
        "Zenodo ответил HTTP {status}. Повторите попытку позже.",
        "Zenodo respondió HTTP {status}. Inténtalo más tarde."),
    "Unexpected Zenodo response. Please try again.": (
        "ردّ غير متوقّع من Zenodo. حاول من جديد.",
        "Zenodo 的响应异常。请再试一次。",
        "Réponse inattendue de Zenodo. Veuillez réessayer.",
        "Неожиданный ответ Zenodo. Повторите попытку.",
        "Respuesta inesperada de Zenodo. Vuelve a intentarlo."),
    "This record is too large to display. Open it directly in Zenodo.": (
        "هذا السجل أكبر من أن يُعرض هنا. افتحه مباشرة في Zenodo.",
        "此记录过大，无法显示。请直接在 Zenodo 中打开。",
        "Cette notice est trop volumineuse pour être affichée. Ouvrez-la directement dans Zenodo.",
        "Эта запись слишком велика для показа. Откройте её прямо в Zenodo.",
        "Este registro es demasiado grande para mostrarlo. Ábrelo directamente en Zenodo."),
    "Zenodo is responding very slowly right now and timed out. Wait a minute, then try again.": (
        "يستجيب Zenodo ببطء شديد الآن وانتهت المهلة. انتظر دقيقة ثم حاول من جديد.",
        "Zenodo 目前响应很慢，请求已超时。请等一分钟后再试。",
        "Zenodo répond très lentement en ce moment et le délai est dépassé. Attendez une minute, puis réessayez.",
        "Zenodo сейчас отвечает очень медленно, время ожидания истекло. Подождите минуту и повторите попытку.",
        "Zenodo responde muy despacio en este momento y se agotó el tiempo de espera. Espera un minuto y vuelve a intentarlo."),
    "Zenodo could not be reached or returned an unreadable response. Please try again later.": (
        "تعذّر الوصول إلى Zenodo أو كان ردّه غير مقروء. حاول لاحقًا.",
        "无法连接 Zenodo，或其响应无法读取。请稍后再试。",
        "Zenodo est injoignable ou a renvoyé une réponse illisible. Réessayez plus tard.",
        "Zenodo недоступен или вернул нечитаемый ответ. Повторите попытку позже.",
        "No se pudo conectar con Zenodo o su respuesta no se pudo leer. Inténtalo más tarde."),
    "The returned record did not match the requested Zenodo identifier.": (
        "السجل الذي ورد لا يطابق معرّف Zenodo المطلوب.",
        "返回的记录与所请求的 Zenodo 标识符不符。",
        "La notice reçue ne correspond pas à l’identifiant Zenodo demandé.",
        "Полученная запись не соответствует запрошенному идентификатору Zenodo.",
        "El registro recibido no coincide con el identificador de Zenodo solicitado."),
    "Use public keywords without credentials, email addresses or URLs. To look up a Zenodo link, use the record tool.": (
        "استخدم كلمات مفتاحية عامة بلا بيانات دخول أو عناوين بريد إلكتروني أو روابط. للبحث عن رابط Zenodo استخدم أداة السجل.",
        "请使用公开关键词，不要包含登录凭据、电子邮件地址或网址。要查询 Zenodo 链接，请使用记录工具。",
        "Utilisez des mots-clés publics, sans identifiants de connexion, adresses électroniques ni URL. Pour un lien Zenodo, utilisez l’outil de notice.",
        "Используйте общедоступные ключевые слова без учётных данных, адресов электронной почты и ссылок. Для ссылки Zenodo используйте инструмент записи.",
        "Usa palabras clave públicas, sin credenciales, correos electrónicos ni direcciones web. Para un enlace de Zenodo, usa la herramienta de registro."),
    "Zenodo did not return a usable result list.": (
        "لم يُعد Zenodo قائمة نتائج صالحة للاستخدام.",
        "Zenodo 未返回可用的结果列表。",
        "Zenodo n’a pas renvoyé de liste de résultats exploitable.",
        "Zenodo не вернул пригодного списка результатов.",
        "Zenodo no devolvió una lista de resultados utilizable."),
    "Zenodo returned no usable record identifiers and titles. Try another page or check the source.": (
        "لم يُعد Zenodo معرّفات وعناوين سجلات صالحة للاستخدام. جرّب صفحة أخرى أو راجع المصدر.",
        "Zenodo 未返回可用的记录标识符和标题。请尝试其他页，或查看来源。",
        "Zenodo n’a renvoyé ni identifiants ni titres exploitables. Essayez une autre page ou consultez la source.",
        "Zenodo не вернул пригодных идентификаторов и заголовков записей. Попробуйте другую страницу или проверьте источник.",
        "Zenodo no devolvió identificadores ni títulos utilizables. Prueba otra página o consulta la fuente."),
    "Use public text in editable draft fields only. Remove credentials, signed links and email addresses. "
    "DOI, source, access and license are immutable.": (
        "استخدم نصًا عامًا في حقول المسودة القابلة للتحرير فقط. احذف بيانات الدخول والروابط الموقّعة وعناوين البريد الإلكتروني. لا يمكن تغيير DOI والمصدر والوصول والترخيص.",
        "仅在可编辑的草稿字段中使用公开文本。请删除登录凭据、签名链接和电子邮件地址。DOI、来源、访问权限和许可不可更改。",
        "N’utilisez que du texte public dans les champs modifiables. Retirez les identifiants de connexion, les liens signés et les adresses électroniques. Le DOI, la source, l’accès et la licence ne sont pas modifiables.",
        "Вносите только общедоступный текст в редактируемые поля черновика. Удалите учётные данные, подписанные ссылки и адреса электронной почты. DOI, источник, доступ и лицензию изменить нельзя.",
        "Usa solo texto público en los campos editables del borrador. Quita credenciales, enlaces firmados y correos electrónicos. El DOI, la fuente, el acceso y la licencia no se pueden cambiar."),
    "Zenodo returned unexpected metadata. Check the source record directly.": (
        "أعاد Zenodo بيانات وصفية غير متوقّعة. راجع السجل الأصلي مباشرة.",
        "Zenodo 返回了异常的元数据。请直接查看来源记录。",
        "Zenodo a renvoyé des métadonnées inattendues. Consultez directement la notice d’origine.",
        "Zenodo вернул неожиданные метаданные. Проверьте исходную запись напрямую.",
        "Zenodo devolvió metadatos inesperados. Consulta directamente el registro de origen."),
    "The title or creator list is incomplete. Verify the source at {url}": (
        "العنوان أو قائمة المؤلفين غير مكتملة. راجع المصدر: {url}",
        "标题或作者列表不完整。请核对来源：{url}",
        "Le titre ou la liste des auteurs est incomplet. Vérifiez la source : {url}",
        "Заголовок или список авторов неполон. Проверьте источник: {url}",
        "El título o la lista de autores está incompleto. Verifica la fuente: {url}"),
    "Over 100 creators. Download the full citation from {url}": (
        "عدد المؤلفين يتجاوز 100. نزّل الاستشهاد الكامل من {url}",
        "作者超过 100 位。请从此处下载完整引文：{url}",
        "Plus de 100 auteurs. Téléchargez la citation complète : {url}",
        "Более 100 авторов. Скачайте полную ссылку для цитирования: {url}",
        "Más de 100 autores. Descarga la cita completa en {url}"),
    "Citation metadata could not be prepared.": (
        "تعذّر إعداد بيانات الاستشهاد.",
        "无法生成引文元数据。",
        "Les métadonnées de citation n’ont pas pu être préparées.",
        "Не удалось подготовить метаданные для цитирования.",
        "No se pudieron preparar los metadatos de la cita."),
    # Checks of a record
    "The concept identifier resolved to record {id}. Use the release DOI or this record link for reproducibility.": (
        "أدّى المعرّف العام للإصدارات إلى السجل {id}. لإمكان إعادة النتائج استخدم DOI الخاص بالإصدار أو رابط هذا السجل.",
        "概念标识符指向记录 {id}。为保证可重复性，请使用该版本的 DOI 或此记录的链接。",
        "L’identifiant commun aux versions mène à la notice {id}. Pour la reproductibilité, utilisez le DOI de la version ou le lien de cette notice.",
        "Общий идентификатор версий привёл к записи {id}. Для воспроизводимости используйте DOI версии или ссылку на эту запись.",
        "El identificador común a las versiones lleva al registro {id}. Para la reproducibilidad, usa el DOI de la versión o el enlace de este registro."),
    "A newer version exists. This result describes the requested release.": (
        "يوجد إصدار أحدث. تصف هذه النتيجة الإصدار المطلوب.",
        "存在更新的版本。此结果描述的是所请求的版本。",
        "Une version plus récente existe. Ce résultat décrit la version demandée.",
        "Существует более новая версия. Этот результат описывает запрошенную версию.",
        "Existe una versión más reciente. Este resultado describe la versión solicitada."),
    "No release DOI available. Use the exact record URL.": (
        "لا يوجد DOI لهذا الإصدار. استخدم رابط السجل نفسه.",
        "此版本没有 DOI。请使用该记录的确切网址。",
        "Aucun DOI pour cette version. Utilisez l’adresse exacte de la notice.",
        "У этой версии нет DOI. Используйте точный адрес записи.",
        "Esta versión no tiene DOI. Usa la dirección exacta del registro."),
    "Cite {doi} for this release. The family DOI {concept} can resolve to a different release later.": (
        "استشهد بهذا الإصدار بالمعرّف {doi}. قد يؤدي DOI العام للإصدارات {concept} إلى إصدار آخر لاحقًا.",
        "引用此版本时请使用 {doi}。各版本共用的 DOI {concept} 以后可能指向其他版本。",
        "Citez {doi} pour cette version. Le DOI commun aux versions {concept} peut mener plus tard à une autre version.",
        "Для этой версии цитируйте {doi}. Общий DOI версий {concept} позже может вести к другой версии.",
        "Cita {doi} para esta versión. El DOI común a las versiones {concept} puede llevar más adelante a otra versión."),
    "Creator metadata is missing.": (
        "بيانات المؤلفين مفقودة.", "缺少作者元数据。", "Les métadonnées des auteurs manquent.",
        "Нет метаданных об авторах.", "Faltan los metadatos de los autores."),
    "Only part of the creator list is displayed. Check all names against the source before citing.": (
        "يظهر جزء من قائمة المؤلفين فقط. طابق كل الأسماء مع المصدر قبل الاستشهاد.",
        "仅显示了部分作者。引用前请对照来源核对所有姓名。",
        "Seule une partie de la liste des auteurs est affichée. Vérifiez tous les noms à la source avant de citer.",
        "Показана только часть списка авторов. Перед цитированием сверьте все имена с источником.",
        "Solo se muestra una parte de la lista de autores. Comprueba todos los nombres en la fuente antes de citar."),
    "Title missing.": ("العنوان مفقود.", "缺少标题。", "Titre manquant.", "Нет заголовка.", "Falta el título."),
    "Publication date missing.": (
        "تاريخ النشر مفقود.", "缺少出版日期。", "Date de publication manquante.", "Нет даты публикации.",
        "Falta la fecha de publicación."),
    "No license identified. Verify reuse terms with the source.": (
        "لم يُحدَّد ترخيص. تحقّق من شروط إعادة الاستخدام لدى المصدر.",
        "未发现许可信息。请向来源核实再利用条款。",
        "Aucune licence indiquée. Vérifiez les conditions de réutilisation à la source.",
        "Лицензия не указана. Уточните условия повторного использования в источнике.",
        "No se identificó ninguna licencia. Verifica las condiciones de reutilización en la fuente."),
    "File access is {access}. Only public metadata was used.": (
        "حالة الوصول إلى الملفات: {access}. استُخدمت البيانات الوصفية العامة فقط.",
        "文件访问状态：{access}。仅使用了公开元数据。",
        "Accès aux fichiers : {access}. Seules les métadonnées publiques ont été utilisées.",
        "Доступ к файлам: {access}. Использованы только общедоступные метаданные.",
        "Acceso a los archivos: {access}. Solo se usaron metadatos públicos."),
    "The file list is partial. Check the record for the complete manifest.": (
        "قائمة الملفات جزئية. راجع السجل للاطلاع على القائمة الكاملة.",
        "文件列表不完整。请在记录页面查看完整清单。",
        "La liste des fichiers est partielle. Consultez la notice pour la liste complète.",
        "Список файлов неполон. Полный перечень смотрите в записи.",
        "La lista de archivos es parcial. Consulta el registro para ver la lista completa."),
    "Some files lack reported checksums.": (
        "بعض الملفات بلا مجاميع تحقّق معلنة.", "部分文件没有给出校验和。",
        "Certains fichiers n’ont pas de somme de contrôle indiquée.", "Для некоторых файлов не указаны контрольные суммы.",
        "Algunos archivos no tienen suma de verificación."),
    # Comparison
    "One or both file lists are incomplete or unavailable. No file differences inferred.": (
        "إحدى قائمتي الملفات أو كلتاهما غير مكتملة أو غير متاحة. لم تُستنتج أي فروق بين الملفات.",
        "一个或两个文件列表不完整或不可用。未推断文件差异。",
        "Une des listes de fichiers, ou les deux, est incomplète ou indisponible. Aucune différence de fichiers n’a été déduite.",
        "Один или оба списка файлов неполны или недоступны. Выводы о различиях файлов не делались.",
        "Una o ambas listas de archivos están incompletas o no disponibles. No se dedujo ninguna diferencia entre archivos."),
    "Compared by filename, reported byte size and checksum, without downloading files. "
    "A rename appears as removal and addition.": (
        "جرت المقارنة حسب اسم الملف والحجم المعلن بالبايت ومجموع التحقّق، دون تنزيل الملفات. تظهر إعادة التسمية كحذف وإضافة.",
        "按文件名、所报告的字节大小和校验和进行比较，未下载文件。重命名会显示为删除加新增。",
        "Comparaison par nom de fichier, taille en octets et somme de contrôle indiquées, sans téléchargement. Un renommage apparaît comme un retrait et un ajout.",
        "Сравнение по имени файла, указанному размеру в байтах и контрольной сумме, без скачивания файлов. Переименование выглядит как удаление и добавление.",
        "Comparación por nombre de archivo, tamaño en bytes y suma de verificación indicados, sin descargar archivos. Un cambio de nombre aparece como eliminación y adición."),
    "Both identifiers resolve to the same release.": (
        "يؤدي المعرّفان إلى الإصدار نفسه.", "两个标识符指向同一版本。", "Les deux identifiants mènent à la même version.",
        "Оба идентификатора ведут к одной и той же версии.", "Ambos identificadores llevan a la misma versión."),
    "Same Zenodo version family.": (
        "إصدارات من العمل نفسه في Zenodo.", "属于 Zenodo 上同一作品的不同版本。", "Versions d’une même publication Zenodo.",
        "Версии одной и той же публикации Zenodo.", "Versiones de una misma publicación de Zenodo."),
    "Different Zenodo version families.": (
        "عملان مختلفان في Zenodo.", "属于 Zenodo 上的不同作品。", "Publications Zenodo différentes.",
        "Разные публикации Zenodo.", "Publicaciones de Zenodo diferentes."),
    "Version relationship unconfirmed.": (
        "لم تتأكّد العلاقة بين الإصدارين.", "版本关系未确认。", "Lien entre les versions non confirmé.",
        "Связь между версиями не подтверждена.", "Relación entre versiones sin confirmar."),
    "Creator information is incomplete. Verify the author lists at the source.": (
        "معلومات المؤلفين غير مكتملة. راجع قوائم المؤلفين لدى المصدر.",
        "作者信息不完整。请在来源处核对作者列表。",
        "Les informations sur les auteurs sont incomplètes. Vérifiez les listes d’auteurs à la source.",
        "Сведения об авторах неполны. Проверьте списки авторов в источнике.",
        "La información de los autores está incompleta. Verifica las listas de autores en la fuente."),
    "The concept identifiers and DOIs disagree. Verify each release at the source.": (
        "المعرّفات العامة للإصدارات ومعرّفات DOI غير متوافقة. راجع كل إصدار لدى المصدر.",
        "概念标识符与 DOI 不一致。请在来源处核对每个版本。",
        "Les identifiants communs aux versions et les DOI ne concordent pas. Vérifiez chaque version à la source.",
        "Общие идентификаторы версий и DOI не согласуются. Проверьте каждую версию в источнике.",
        "Los identificadores comunes a las versiones y los DOI no coinciden. Verifica cada versión en la fuente."),
}
