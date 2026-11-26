"""Reviewed NTUA catalogue identity facts; no source app code or PDFs bundled."""
from .model import Alias, Catalogue, Course, Source, course_id
from .adapters import exam_atlas, flow_map, mplas

GUIDE_URL = 'https://www.ece.ntua.gr/api/files/display?filename=odhgos2526.pdf&itemId=89774465-2dc2-11f1-bbfc-000c296d8b20&type=documents'

# 48 core table rows, guide 2025-26 pp. 47-50. Code, title, category and offering flag only.
CORE = '''
47|9.2.3132.1|Γραμμική Άλγεβρα|required
47|3.5.3353.1|Λογική Σχεδίαση Ψηφιακών Συστημάτων|required
47|9.2.3131.1|Μαθηματική Ανάλυση (Συναρτήσεις μιας Μεταβλητής)|required
47|3.4.3020.1|Προγραμματισμός Ηλεκτρονικών Υπολογιστών|required
47|9.4.3049.1|Φυσική I (Μηχανική)|required
47|9.1.3027.1|Ιστορία των Επιστημονικών και Φιλοσοφικών Ιδεών|choice
47|9.1.3028.1|Κοινωνιολογία της Επιστήμης και της Τεχνολογίας|choice
47|9.1.3048.1|Φιλοσοφία|choice
47|0.3037.1|Αγγλική Γλώσσα|language
47|0.3038.1|Γαλλική Γλώσσα|language
48|3.2.3185.2|Ανάλυση Γραμμικών Κυκλωμάτων|required
48|9.2.3374.2|Διαφορικές Εξισώσεις|required
48|3.2.3375.2|Δομή και Ηλεκτρικές Ιδιότητες Υλικών|required
48|9.2.3137.2|Μαθηματική Ανάλυση (Συναρτήσεις Πολλών Μεταβλητών - Διανυσματική Ανάλυση)|required
48|3.4.3138.2|Προγραμματιστικές Τεχνικές|required
48|9.3.3083.2|Μηχανική (Κινηματική - Δυναμική του Στερεού Σώματος)|choice
48|9.3.3376.2|Τεχνική Μηχανική|choice
48|0.3039.2|Αγγλική Γλώσσα|language
48|0.3088.2|Γαλλική Γλώσσα|language
48|3.5.3386.3|Εισαγωγικό Εργαστήριο Ηλεκτρονικής και Τηλεπικοινωνιών|required
48|3.7.3387.3|Ηλεκτρικές Μετρήσεις|required
48|3.4.3355.3|Θεμελιώδη Θέματα Επιστήμης Υπολογιστών|required
48|9.2.3282.3|Θεωρία Πιθανοτήτων και Στατιστική|required
48|3.3.3173.3|Σήματα και Συστήματα|required
48|3.7.3371.3|Οργάνωση και Διοίκηση|choice
48|9.1.3079.3|Πολιτική Οικονομία|choice
48|0.3089.3|Αγγλική Γλώσσα|language
48|0.3090.3|Γαλλική Γλώσσα|language
49|3.5.3012.4|Δίκτυα Επικοινωνιών|required
49|3.5.3069.4|Ηλεκτρονική I|required
49|9.4.3102.4|Κυματική και Κβαντική Φυσική|required
49|3.1.3342.4|Στατικά Ηλεκτρικά και Μαγνητικά Πεδία|required
49|3.5.3286.4|Στοχαστικά Συστήματα και Επικοινωνίες|required
49|3.6.3243.4|Αξιοπιστία και Έλεγχος Ποιότητας Συστημάτων|choice-not-taught
49|9.2.3008.4|Αριθμητική Ανάλυση|choice
49|3.4.3209.4|Διακριτά Μαθηματικά|choice
49|9.2.3390.4|Μιγαδικές Συναρτήσεις|choice
49|0.3040.4|Αγγλική Γλώσσα|language
49|0.3041.4|Γαλλική Γλώσσα|language
49|3.4.3357.5|Αρχιτεκτονική Υπολογιστών|required
49|3.6.3388.5|Βιομηχανική Ηλεκτρονική|required
49|3.1.3340.5|Δυναμικά Ηλεκτρομαγνητικά Πεδία|required
49|3.6.3285.5|Εισαγωγή στα Συστήματα Ηλεκτρικής Ενέργειας (ΣΗΕ)|required
49|3.2.3389.5|Εισαγωγή στις Τηλεπικοινωνίες|required
49|3.3.3177.5|Εισαγωγή στον Αυτόματο Έλεγχο|required
50|3.3.3068.6|Θεωρία Δικτύων και Κυκλωμάτων|choice
50|3.7.3035.7|Ηλεκτρολογικό Σχέδιο|required
50|3.4.3403.7|Μηχανική Μάθηση|choice
'''


def guide_ref(page):
    return Source('guide', GUIDE_URL, '2025-26:2025-10', f'page:{page}', '2025-26')


def core_courses():
    result = []
    for line in CORE.strip().splitlines():
        page, code, title, category = line.split('|')
        result.append(Course(guide_ref(page), code, title, int(code.split('.')[-1]), code, category.removesuffix('-not-taught'), not category.endswith('-not-taught')))
    return result


HISTORICAL_GUIDE_URL = 'https://www.ece.ntua.gr/api/files/display?filename=odhgosspoudwn2425-2.pdf&itemId=8362f832-c63e-11f0-96dc-000c296d8b20&type=documents'


def historical_conflicts():
    source = Source('guide', HISTORICAL_GUIDE_URL, '2024-25:2024-10', 'page:47', '2024-25')
    return [Course(source, code, title, int(code[-1]), code, 'required', True)
            for code, title in (('3.1.3340.4', 'Ηλεκτρομαγνητικά Πεδία Α'),
                                ('3.1.3342.5', 'Ηλεκτρομαγνητικά Πεδία Β'))]


# Exact source keys only; each mapping reviewed against the guide table and source.
ALIAS_ROWS = (
    ('mplas', '1o_Εξάμηνο/Λογική_Σχεδιάση_Ψηφιακών_Συστημάτων', '3.5.3353.1', 47),
    ('mplas', '1o_Εξάμηνο/Φυσική_Ι_(Μηχανική)', '9.4.3049.1', 47),
    ('mplas', '2o_Εξάμηνο/Μαθηματική_Ανάλυση_(Συναρτήσεις_Πολλών_Μεταβλητών-Διανυσματική_Ανάλυση)', '9.2.3137.2', 48),
    ('mplas', '2o_Εξάμηνο/Μηχανική_(Κινηματική-Δυναμική_του_Στερεού_Σώματος)', '9.3.3083.2', 48),
    ('mplas', '4ο_Εξάμηνο/Ηλεκτρονική_Ι', '3.5.3069.4', 49),
    ('mplas', '4ο_Εξάμηνο/Στατικά_Ηλεκτρικά_&_Μαγνητικά_Πεδία', '3.1.3342.4', 49),
    ('atlas', 'Φυσική Ι (Μηχανική)', '9.4.3049.1', 47),
    ('atlas', 'Ιστορία των Επιστημονικών & Φιλοσοφικών Ιδεών', '9.1.3027.1', 47),
    ('atlas', 'Μαθηματική Ανάλυση (Συναρτήσεις Πολλών Μεταβλητών)', '9.2.3137.2', 48),
    ('atlas', 'Μηχανική (Κινηματική Δυναμική του Στερεού Σώματος)', '9.3.3083.2', 48),
    ('atlas', 'Θεμελιώδη Θέματα Επιστήμης Υπολογιστών', '3.4.3355.3', 48),
    ('atlas', 'Θεωρία Πιθανοτήτων & Στατιστική', '9.2.3282.3', 48),
    ('atlas', 'Στατικά Ηλεκτρικά & Μαγνητικά Πεδία', '3.1.3342.4', 49),
    ('atlas', 'Ηλεκτρονική Ι', '3.5.3069.4', 49),
    ('atlas', 'Εισαγωγή στα Συστήματα Ηλεκτρικής Ενέργειας', '3.6.3285.5', 49),
)


def reviewed_aliases():
    return tuple(Alias(kind, key, course_id(code), guide_ref(page)) for kind, key, code, page in ALIAS_ROWS)


def reconcile(tree, flow_text, atlas_text, mplas_source, flow_source, atlas_source, guide_rows=(), aliases=()):
    """Build union; unresolved titles stay separate. The guide is not filtered by exams."""
    materials, folders, artifacts, warnings = mplas(tree, mplas_source)
    courses, exams = exam_atlas(atlas_text, atlas_source)
    catalogue = Catalogue(core_courses() + historical_conflicts() + list(guide_rows) + flow_map(flow_text, flow_source) + materials + courses,
                          reviewed_aliases() + tuple(aliases))
    return catalogue, exams, folders, artifacts, warnings
