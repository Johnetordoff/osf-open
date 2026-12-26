"""What only Finder for Internet Archive says, in the languages of finder_text.py: Arabic, Chinese, French, Russian, Spanish.

The translations were drafted with AI and have not been reviewed by native speakers.
"""
TEXT = {
    "Could not reach archive.org. Try later.": (
        "تعذّر الوصول إلى archive.org. حاول لاحقًا.", "无法连接 archive.org。请稍后再试。",
        "archive.org est injoignable. Réessayez plus tard.", "Не удалось подключиться к archive.org. Повторите попытку позже.",
        "No se pudo conectar con archive.org. Inténtalo más tarde."),
    "archive.org redirected the request somewhere unexpected. Nothing was followed.": (
        "أعاد archive.org توجيه الطلب إلى موضع غير متوقّع. لم تُتبَع إعادة التوجيه.",
        "archive.org 将请求重定向到了意外的地址。未跟随重定向。",
        "archive.org a redirigé la requête vers une adresse inattendue. La redirection n’a pas été suivie.",
        "archive.org перенаправил запрос на неожиданный адрес. Перенаправление не выполнялось.",
        "archive.org redirigió la solicitud a una dirección inesperada. No se siguió la redirección."),
    "Internet Archive search is not available right now. This is not an empty result. Try later.": (
        "البحث في Internet Archive غير متاح الآن. هذا لا يعني عدم وجود نتائج. حاول لاحقًا.",
        "Internet Archive 搜索目前不可用。这并不表示没有结果。请稍后再试。",
        "La recherche d’Internet Archive n’est pas disponible pour le moment. Cela ne veut pas dire qu’il n’y a aucun résultat. Réessayez plus tard.",
        "Поиск Internet Archive сейчас недоступен. Это не означает, что результатов нет. Повторите попытку позже.",
        "La búsqueda de Internet Archive no está disponible en este momento. Esto no significa que no haya resultados. Inténtalo más tarde."),
    "archive.org did not return readable data. Try later.": (
        "لم يُعد archive.org بيانات مقروءة. حاول لاحقًا.", "archive.org 未返回可读取的数据。请稍后再试。",
        "archive.org n’a pas renvoyé de données lisibles. Réessayez plus tard.",
        "archive.org не вернул читаемых данных. Повторите попытку позже.",
        "archive.org no devolvió datos legibles. Inténtalo más tarde."),
    "archive.org is limiting requests. Stop here and wait before another lookup.": (
        "يحدّ archive.org من عدد الطلبات. توقّف هنا وانتظر قبل أي بحث آخر.",
        "archive.org 正在限制请求。请就此停止，稍后再进行查询。",
        "archive.org limite les requêtes. Arrêtez-vous ici et attendez avant une nouvelle recherche.",
        "archive.org ограничивает запросы. Остановитесь и подождите перед следующим поиском.",
        "archive.org está limitando las solicitudes. Detente aquí y espera antes de otra consulta."),
    "Use public keywords without credentials, email addresses or URLs. Use archive_inspect for an identifier.": (
        "استخدم كلمات مفتاحية عامة بلا بيانات دخول أو عناوين بريد إلكتروني أو روابط. للبحث عن معرّف استخدم archive_inspect.",
        "请使用公开关键词，不要包含登录凭据、电子邮件地址或网址。要查询标识符，请使用 archive_inspect。",
        "Utilisez des mots-clés publics, sans identifiants de connexion, adresses électroniques ni URL. Pour un identifiant, utilisez archive_inspect.",
        "Используйте общедоступные ключевые слова без учётных данных, адресов электронной почты и ссылок. Для идентификатора используйте archive_inspect.",
        "Usa palabras clave públicas, sin credenciales, correos electrónicos ni direcciones web. Para un identificador, usa archive_inspect."),
    "Check the inputs: an item identifier or archive.org/details link, public keywords, simple field names, "
    "up to 100 expected files with unique names, and full MD5, SHA-1 or SHA-256 values.": (
        "راجع المدخلات: معرّف مادة أو رابط archive.org/details، وكلمات مفتاحية عامة، وأسماء حقول بسيطة، وما لا يزيد على 100 ملف متوقّع بأسماء غير مكرّرة، وقيم MD5 أو SHA-1 أو SHA-256 كاملة.",
        "请检查输入：条目标识符或 archive.org/details 链接、公开关键词、简单的字段名、最多 100 个名称不重复的预期文件，以及完整的 MD5、SHA-1 或 SHA-256 值。",
        "Vérifiez les données saisies : un identifiant ou un lien archive.org/details, des mots-clés publics, des noms de champs simples, jusqu’à 100 fichiers attendus aux noms uniques et des valeurs MD5, SHA-1 ou SHA-256 complètes.",
        "Проверьте ввод: идентификатор или ссылка archive.org/details, общедоступные ключевые слова, простые имена полей, не более 100 ожидаемых файлов с неповторяющимися именами и полные значения MD5, SHA-1 или SHA-256.",
        "Revisa los datos: un identificador o enlace archive.org/details, palabras clave públicas, nombres de campo sencillos, hasta 100 archivos esperados con nombres únicos y valores MD5, SHA-1 o SHA-256 completos."),
    "That public item or file could not be confirmed. Check the identifier and the exact file name.": (
        "تعذّر تأكيد هذه المادة العامة أو هذا الملف. تحقّق من المعرّف ومن اسم الملف بدقّة.",
        "无法确认该公开条目或文件。请检查标识符和确切的文件名。",
        "Cet élément ou ce fichier public n’a pas pu être confirmé. Vérifiez l’identifiant et le nom exact du fichier.",
        "Не удалось подтвердить этот общедоступный объект или файл. Проверьте идентификатор и точное имя файла.",
        "No se pudo confirmar ese elemento o archivo público. Comprueba el identificador y el nombre exacto del archivo."),
    "The archive.org response could not be verified. Open the item page to check it.": (
        "تعذّر التحقّق من ردّ archive.org. افتح صفحة المادة لمراجعته.",
        "无法验证 archive.org 的响应。请打开条目页面核对。",
        "La réponse d’archive.org n’a pas pu être vérifiée. Ouvrez la page de l’élément pour la contrôler.",
        "Не удалось проверить ответ archive.org. Откройте страницу объекта, чтобы сверить его.",
        "No se pudo verificar la respuesta de archive.org. Abre la página del elemento para comprobarla."),
    "This item's metadata is over the safe size limit. Open the item page instead.": (
        "البيانات الوصفية لهذه المادة تتجاوز حدّ الحجم الآمن. افتح صفحة المادة بدلًا من ذلك.",
        "该条目的元数据超过了安全大小上限。请改为打开条目页面。",
        "Les métadonnées de cet élément dépassent la taille autorisée. Ouvrez plutôt la page de l’élément.",
        "Метаданные этого объекта превышают безопасный размер. Откройте страницу объекта.",
        "Los metadatos de este elemento superan el tamaño seguro. Abre la página del elemento."),
    "That file is over the 16 MiB limit for a check. Download it yourself and compare its SHA-256.": (
        "يتجاوز هذا الملف حدّ الفحص البالغ 16 MiB. نزّله بنفسك وقارن قيمة SHA-256.",
        "该文件超过 16 MiB 的核验上限。请自行下载并比对其 SHA-256。",
        "Ce fichier dépasse la limite de 16 MiB pour une vérification. Téléchargez-le vous-même et comparez son SHA-256.",
        "Файл превышает предел проверки в 16 MiB. Скачайте его сами и сравните SHA-256.",
        "Ese archivo supera el límite de 16 MiB para una comprobación. Descárgalo y compara su SHA-256."),
    "Only files marked original can be checked. Archive.org makes the others itself.": (
        "لا يمكن فحص إلا الملفات المعلَّمة بكلمة original. أما الملفات الأخرى فينشئها Archive.org بنفسه.",
        "只能核验标记为 original 的文件。其他文件由 Archive.org 自行生成。",
        "Seuls les fichiers marqués original peuvent être vérifiés. Archive.org crée les autres lui-même.",
        "Проверить можно только файлы с пометкой original. Остальные Archive.org создаёт сам.",
        "Solo se pueden comprobar los archivos marcados como original. Archive.org genera los demás."),
    "archive.org returned HTTP {status}. Try later.": (
        "أجاب archive.org بالرمز HTTP {status}. حاول لاحقًا.", "archive.org 返回了 HTTP {status}。请稍后再试。",
        "archive.org a répondu HTTP {status}. Réessayez plus tard.", "archive.org ответил HTTP {status}. Повторите попытку позже.",
        "archive.org respondió HTTP {status}. Inténtalo más tarde."),
    "Unexpected response. Nothing was confirmed.": (
        "ردّ غير متوقّع. لم يُؤكَّد أي شيء.", "响应异常。未确认任何内容。", "Réponse inattendue. Rien n’a été confirmé.",
        "Неожиданный ответ. Ничего не подтверждено.", "Respuesta inesperada. No se confirmó nada."),
    "A match shows this copy equals the file you hashed. It does not show the content is correct.": (
        "يدلّ التطابق على أن هذه النسخة مساوية للملف الذي حسبت بصمته. ولا يدلّ على صحّة المحتوى.",
        "匹配表示此副本与您计算哈希值的文件相同，并不表示内容正确。",
        "Une correspondance montre que cette copie est identique au fichier dont vous avez calculé l’empreinte. Elle ne montre pas que le contenu est exact.",
        "Совпадение показывает, что эта копия равна файлу, хеш которого вы вычислили. Оно не показывает, что содержание верно.",
        "Una coincidencia muestra que esta copia es igual al archivo cuyo hash calculaste. No muestra que el contenido sea correcto."),
}
