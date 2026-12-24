"""This plugin's own help sentences in Arabic, Chinese, French, Russian and Spanish, added to the shared ones."""
from finder_text import TEXT

BUNDLE_TEXT = {
    "An arXiv ID such as 1706.03762, its arxiv.org link or its 10.48550 DOI.": (
        "معرّف arXiv مثل 1706.03762 أو رابطه على arxiv.org أو معرّف DOI الذي يبدأ بـ 10.48550.",
        "arXiv ID（例如 1706.03762）、其 arxiv.org 链接或以 10.48550 开头的 DOI。",
        "Un identifiant arXiv tel que 1706.03762, son lien arxiv.org ou son DOI en 10.48550.",
        "Идентификатор arXiv, например 1706.03762, ссылка на него на arxiv.org или его DOI 10.48550.",
        "Un ID de arXiv, como 1706.03762, su enlace de arxiv.org o su DOI 10.48550."),
    "Use a dataset ID such as {example}, or its link on {site}.": (
        "استخدم معرّف مجموعة بيانات مثل {example} أو رابطها على {site}.",
        "请使用数据集 ID（例如 {example}）或其在 {site} 上的链接。",
        "Utilisez un identifiant de jeu de données tel que {example} ou son lien sur {site}.",
        "Используйте идентификатор набора данных, например {example}, или ссылку на него на сайте {site}.",
        "Usa el ID de un conjunto de datos, como {example}, o su enlace en {site}."),
    "Use the record number of a traffic count, such as 187163.": (
        "استخدم رقم سجل إحصاء مروري، مثل 187163.",
        "请使用交通量统计的记录编号，例如 187163。",
        "Utilisez le numéro d’enregistrement d’un comptage routier, par exemple 187163.",
        "Используйте номер записи учёта движения, например 187163.",
        "Usa el número de registro de un aforo de tráfico, como 187163."),
    "Use a GBIF occurrence number such as {example}, or its link on gbif.org.": (
        "استخدم رقم سجل في GBIF مثل {example} أو رابطه على gbif.org.",
        "请使用 GBIF 出现记录编号（例如 {example}）或其在 gbif.org 上的链接。",
        "Utilisez un numéro d’occurrence GBIF tel que {example} ou son lien sur gbif.org.",
        "Используйте номер записи GBIF, например {example}, или ссылку на неё на gbif.org.",
        "Usa un número de registro de GBIF, como {example}, o su enlace en gbif.org."),
    "Use a gene symbol such as BRCA1, an Ensembl gene ID or a gnomAD gene link.": (
        "استخدم رمز جين مثل BRCA1 أو معرّف الجين في Ensembl أو رابط الجين في gnomAD.",
        "请使用基因符号（例如 BRCA1）、Ensembl 基因 ID 或 gnomAD 基因链接。",
        "Utilisez un symbole de gène tel que BRCA1, un identifiant de gène Ensembl ou un lien de gène gnomAD.",
        "Используйте символ гена, например BRCA1, идентификатор гена Ensembl или ссылку на ген в gnomAD.",
        "Usa un símbolo de gen, como BRCA1, un ID de gen de Ensembl o un enlace de gen de gnomAD."),
    "Use the PubMed ID or PubMed link of an article that names Project GENIE.": (
        "استخدم معرّف PubMed أو رابط PubMed لمقالة تذكر Project GENIE.",
        "请使用提到 Project GENIE 的文章的 PubMed ID 或 PubMed 链接。",
        "Utilisez l’identifiant PubMed ou le lien PubMed d’un article qui mentionne Project GENIE.",
        "Используйте PubMed ID или ссылку PubMed на статью, в которой упоминается Project GENIE.",
        "Usa el ID de PubMed o el enlace de PubMed de un artículo que mencione Project GENIE."),
    "Use the DOI, or the OpenAlex ID that a search returned, such as W2302501749.": (
        "استخدم DOI أو معرّف OpenAlex الذي أعاده البحث، مثل W2302501749.",
        "请使用 DOI，或搜索返回的 OpenAlex ID（例如 W2302501749）。",
        "Utilisez le DOI ou l’identifiant OpenAlex renvoyé par une recherche, par exemple W2302501749.",
        "Используйте DOI или идентификатор OpenAlex из результатов поиска, например W2302501749.",
        "Usa el DOI o el ID de OpenAlex que devolvió una búsqueda, como W2302501749."),
}
TEXT.update(BUNDLE_TEXT)
