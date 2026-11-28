"""Starting content of a new study document (T007 slice 1). DesMou's own text, except the
thesis template, which is the pinned third-party template of desmou/documents/assets.py.

Values from the request (title, course, exam, problem) are single-line text; they are
escaped for LaTeX and inserted as plain text in Markdown.
"""

LATEX_SPECIAL = {'\\': r'\textbackslash{}', '{': r'\{', '}': r'\}', '$': r'\$', '&': r'\&', '#': r'\#',
                 '_': r'\_', '%': r'\%', '~': r'\textasciitilde{}', '^': r'\textasciicircum{}'}


def latex_text(value):
    return ''.join(LATEX_SPECIAL.get(c, c) for c in ' '.join(value.split()))


def md_text(value):
    # Plain text in Markdown: neutralise characters that would start markup at line start or
    # inline (the renderer builds text nodes only, so this is about meaning, not safety).
    return ''.join('\\' + c if c in '\\`*_[]<>#|$' else c for c in ' '.join(value.split()))


WORDS = {
    'el': {'course': 'Μάθημα', 'exam': 'Εξέταση', 'problem': 'Θέμα 1', 'method': 'Μεθοδολογία', 'solution': 'Λύση',
           'note': 'Ιδιωτικό πρόχειρο λύσης στο DesMou: μένει σε αυτόν τον υπολογιστή μέχρι να επιλέξεις εσύ να το μοιραστείς.',
           'step1': 'Γράψε ποιον νόμο ή ποια μέθοδο χρησιμοποιείς.', 'step2': 'Δείξε τα βήματα με τις μονάδες τους.',
           'from': 'Από τον νόμο του Ohm:', 'so': 'Επομένως', 'check': 'Έλεγχος: οι μονάδες συμφωνούν.',
           'tip': 'Μαθηματικά: $...$ μέσα στο κείμενο, $$...$$ ή \\[...\\] σε δική τους γραμμή.',
           'blank': 'Νέο έγγραφο', 'private': 'Ιδιωτικό πρόχειρο λύσης (DesMou)'},
    'en': {'course': 'Course', 'exam': 'Exam', 'problem': 'Problem 1', 'method': 'Method', 'solution': 'Solution',
           'note': 'Private solution draft in DesMou: it stays on this computer until you choose to share it.',
           'step1': 'State the law or method you use.', 'step2': 'Show the steps with their units.',
           'from': "From Ohm's law:", 'so': 'Therefore', 'check': 'Check: the units agree.',
           'tip': 'Math: $...$ inside text, $$...$$ or \\[...\\] on lines of their own.',
           'blank': 'New document', 'private': 'Private solution draft (DesMou)'},
}


def markdown(kind, lang, title, course='', exam='', problem=''):
    w = WORDS[lang]
    if kind == 'blank':
        return '# %s\n\n' % md_text(title)
    facts = [('**%s:** %s' % (w[k], md_text(v))) for k, v in (('course', course), ('exam', exam)) if v.strip()]
    lines = ['# ' + md_text(title), '']
    if facts:
        lines += [' · '.join(facts), '']
    lines += ['> ' + w['note'], '', '## ' + (md_text(problem) if problem.strip() else w['problem']), '',
              '### ' + w['method'], '', '1. ' + w['step1'], '2. ' + w['step2'], '',
              '### ' + w['solution'], '', w['from'], '', '$$', 'I = \\frac{V}{R} = \\frac{100\\,\\mathrm{V}}{20\\,\\Omega} = 5\\,\\mathrm{A}', '$$', '',
              '%s $I = 5\\,\\mathrm{A}$. %s' % (w['so'], w['check']), '', '<!-- %s -->' % w['tip'], '']
    return '\n'.join(lines)


# XeLaTeX (recommended) or LuaLaTeX with fontspec/polyglossia; pdfLaTeX with babel/LGR.
# Fonts by file name first (portable across TeX Live/MiKTeX), then common system fonts.
PREAMBLE = r"""\documentclass[a4paper,11pt]{article}
%% Compile with XeLaTeX (recommended), LuaLaTeX or pdfLaTeX.
\usepackage{iftex}
\ifPDFTeX
  \usepackage[utf8]{inputenc}
  \usepackage[LGR,T1]{fontenc}
  \usepackage[english,greek]{babel}
  \usepackage{alphabeta}
\else
  \usepackage{fontspec}
  \IfFontExistsTF{LibertinusSerif-Regular.otf}{%
    \setmainfont{LibertinusSerif}[Extension=.otf, UprightFont=*-Regular, BoldFont=*-Bold, ItalicFont=*-Italic, BoldItalicFont=*-BoldItalic]}{%
  \IfFontExistsTF{DejaVu Serif}{\setmainfont{DejaVu Serif}}{%
  \IfFontExistsTF{Times New Roman}{\setmainfont{Times New Roman}}{%
  \setmainfont{FreeSerif}}}}
  \usepackage{polyglossia}
  \setmainlanguage{greek}
  \setotherlanguage{english}
\fi
\usepackage{amsmath,amssymb}
\usepackage[margin=24mm]{geometry}
\usepackage{graphicx}
\setlength{\parindent}{0pt}
\setlength{\parskip}{5pt}
"""


def latex(kind, lang, title, course='', exam='', problem=''):
    w = WORDS[lang]
    preamble = PREAMBLE if lang == 'el' else PREAMBLE.replace(r'\setmainlanguage{greek}', r'\setmainlanguage{english}').replace(
        r'\setotherlanguage{english}', r'\setotherlanguage{greek}').replace('[english,greek]{babel}', '[greek,english]{babel}')
    if kind == 'blank':
        return preamble + '\n\\begin{document}\n\n\\section*{%s}\n\n\\end{document}\n' % latex_text(title)
    facts = ' --- '.join(latex_text(v) for v in (course, exam) if v.strip())
    heading = latex_text(problem) if problem.strip() else w['problem']
    body = [
        r'\begin{document}', '',
        r'\begin{center}',
        r'  {\Large\bfseries %s\par}' % latex_text(title),
    ]
    if facts:
        body.append(r'  \vspace{3pt}%s\par' % facts)
    body += [r'  \vspace{2pt}{\small\itshape %s\par}' % w['private'], r'\end{center}', '',
             r'\section*{%s}' % heading, '', r'\subsection*{%s}' % w['method'], r'\begin{enumerate}',
             r'  \item %s' % w['step1'], r'  \item %s' % w['step2'], r'\end{enumerate}', '',
             r'\subsection*{%s}' % w['solution'], w['from'], r'\[',
             r'  I = \frac{V}{R} = \frac{100\,\mathrm{V}}{20\,\Omega} = 5\,\mathrm{A}', r'\]',
             r'%s $I = 5\,\mathrm{A}$. %s' % (w['so'], w['check']), '', r'\end{document}', '']
    return preamble + '\n' + '\n'.join(body)
