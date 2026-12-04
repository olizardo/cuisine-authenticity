#!/usr/bin/env python3
"""Generate the manuscript's ASA-style References section.

Every entry is a programmatic record; nothing is hand-typed into the docx.
Run:  python3 scripts/generate_references.py
Outputs a markdown reference list to stdout and, when --docx PATH is given,
inserts the "References" section at the end of the given manuscript docx.

Typography: entries are authored with straight ASCII quotes in the source
list below and normalized to curly quotes (U+201C/U+201D for doubles,
U+2018/U+2019 for singles) on output, per the project's standing doc rule.
"""

import argparse
import re
import sys

# Each entry: (sort_key, ASA-formatted reference string)
# ASA (American Sociological Association) style, 6th ed.:
#   Author, First. Year. "Article Title." Journal Volume(Issue):pages.
#   Author, First. Year. Book Title. City: Publisher.
REFERENCES = [
    (
        "Baumann",
        'Baumann, Shyon, Emily Huddart Kennedy, and Josée Johnston. 2022. '
        '"Moral and Aesthetic Consecration and Higher Status Consumers\' Tastes: '
        'The \'Good\' Food Revolution." Poetics 92:101654.',
    ),
    (
        "Bourdieu",
        'Bourdieu, Pierre. 1984. Distinction: A Social Critique of the Judgement of Taste. '
        'Translated by Richard Nice. Cambridge, MA: Harvard University Press.',
    ),
    (
        "Bourdieu",
        'Bourdieu, Pierre. 1986. "The Forms of Capital." Pp. 241-58 in Handbook of Theory and '
        'Research for the Sociology of Education, edited by John Richardson. New York: Greenwood Press.',
    ),
    (
        "Bürkner",
        'Bürkner, Paul-Christian. 2017. "brms: An R Package for Bayesian Multilevel Models '
        'Using Stan." Journal of Statistical Software 80(1):1-28.',
    ),
    (
        "Bürkner",
        'Bürkner, Paul-Christian. 2018. "Advanced Bayesian Multilevel Modeling with the R '
        'Package brms." The R Journal 10(1):395-411.',
    ),
    (
        "Cappeliez",
        'Cappeliez, Sarah, and Josée Johnston. 2013. "From Meat and Potatoes to \'Real-Deal\' '
        'Rotis: Exploring Everyday Culinary Cosmopolitanism." Poetics 41(5):433-55.',
    ),
    (
        "Carpenter",
        'Carpenter, Bob, Andrew Gelman, Matthew D. Hoffman, Daniel Lee, Ben Goodrich, '
        'Michael Betancourt, Marcus Brubaker, Jiqiang Guo, Peter Li, and Allen Riddell. 2017. '
        '"Stan: A Probabilistic Programming Language." Journal of Statistical Software 76(1):1-32.',
    ),
    (
        "Chan",
        'Chan, Tak Wing. 2019. "Understanding Cultural Omnivores: Social and Political '
        'Attitudes." The British Journal of Sociology 70(3):784-806.',
    ),
    (
        "DeSoucey",
        'DeSoucey, Michaela. 2016. Contested Tastes: Foie Gras and the Politics of Food. '
        'Princeton, NJ: Princeton University Press.',
    ),
    (
        "DiMaggio",
        'DiMaggio, Paul, John Evans, and Bethany Bryson. 1996. "Have American\'s Social '
        'Attitudes Become More Polarized?" American Journal of Sociology 102(3):690-755.',
    ),
    (
        "Fullerton",
        'Fullerton, Andrew S. 2009. "A Conceptual Framework for Ordered Logistic Regression '
        'Models." Sociological Methods & Research 38(2):306-47.',
    ),
    (
        "Gabry",
        'Gabry, Jonah, Rok Češnovar, Andrew Johnson, and Steve Bronder. 2024. cmdstanr: R '
        'Interface to \'CmdStan\'. R package version 0.8.0. https://mc-stan.org/cmdstanr/.',
    ),
    (
        "Gualtieri",
        'Gualtieri, Gillian. 2022. "Is Cuisine Art? Considering Art and Craft as Conceptual '
        'Categories in American Fine Dining." Poetics 95:101705.',
    ),
    (
        "Hahl",
        'Hahl, Oliver, Ezra W. Zuckerman, and Minjae Kim. 2017. "Why Elites Love Authentic '
        'Lowbrow Culture: Overcoming High-Status Denigration with Outsider Art." American '
        'Sociological Review 82(4):828-56.',
    ),
    (
        "Johnston",
        'Johnston, Josée, and Shyon Baumann. 2010. Foodies: Democracy and Distinction in the '
        'Gourmet Foodscape. New York: Routledge.',
    ),
    (
        "Jones",
        'Jones, Bradford S., and Michael E. Sobel. 2000. "Modeling Direction and Intensity in '
        'Semantically Balanced Ordinal Scales: An Assessment of Congressional Incumbent '
        'Approval." American Journal of Political Science 44(1):174-89.',
    ),
    (
        "Kay",
        'Kay, Matthew. 2024a. "ggdist: Visualizations of Distributions and Uncertainty in the '
        'Grammar of Graphics." IEEE Transactions on Visualization and Computer Graphics 30(1):414-24.',
    ),
    (
        "Kay",
        'Kay, Matthew. 2024b. tidybayes: Tidy Data and Geoms for Bayesian Models. R package '
        'version 3.0.7. http://mjskay.github.io/tidybayes/.',
    ),
    (
        "Leschziner",
        'Leschziner, Vanina. 2015. At the Chef\'s Table: Culinary Creativity in Elite '
        'Restaurants. Stanford, CA: Stanford University Press.',
    ),
    (
        "Lizardo",
        'Lizardo, Omar. 2005. "Can Cultural Capital Theory Be Reconsidered in the Light of '
        'World Polity Institutionalism? Evidence from Spain." Poetics 33(2):81-110.',
    ),
    (
        "Lizardo",
        'Lizardo, Omar. 2018. "Bourdieu, Distinction, and Aesthetic Consumption." Pp. 179-94 '
        'in The Oxford Handbook of Consumption, edited by Frederick F. Wherry and Ian Woodward. '
        'New York: Oxford University Press.',
    ),
    (
        "Newman",
        'Newman, George E., and Rosanna K. Smith. 2016. "Kinds of Authenticity." Philosophy '
        'Compass 11(10):609-18.',
    ),
    (
        "R Core Team",
        'R Core Team. 2026. R: A Language and Environment for Statistical Computing. Vienna, '
        'Austria: R Foundation for Statistical Computing. https://www.R-project.org/.',
    ),
    (
        "Raudenbush",
        'Raudenbush, Stephen W. 1993. "A Crossed Random Effects Model for Unbalanced Data with '
        'Applications in Cross-Sectional and Longitudinal Research." Journal of Educational and '
        'Behavioral Statistics 18(4):321-49.',
    ),
    (
        "Rawlings",
        'Rawlings, Craig M., and Clayton Childress. 2023. "The Polarization of Popular Culture: '
        'Tracing the Size, Shape, and Depth of the \'Oil Spill\'." Social Forces 102(4):1582-607.',
    ),
    (
        "Sobel",
        'Sobel, Michael E. 1997. "Modeling Symmetry, Asymmetry, and Change in Ordered Scales '
        'with Midpoints Using Adjacent Category Logit Models for Discrete Data." Sociological '
        'Methods & Research 26(2):213-32.',
    ),
    (
        "Stan Development Team",
        'Stan Development Team. 2024. CmdStan: The Command-Line Interface to Stan. Version '
        '2.39.0. https://mc-stan.org/users/interfaces/cmdstan.',
    ),
    (
        "Vehtari",
        'Vehtari, Aki, Andrew Gelman, and Jonah Gabry. 2017. "Practical Bayesian Model '
        'Evaluation Using Leave-One-Out Cross-Validation and WAIC." Statistics and Computing '
        '27(5):1413-32.',
    ),
    (
        "Watanabe",
        'Watanabe, Sumio. 2010. "Asymptotic Equivalence of Bayes Cross Validation and Widely '
        'Applicable Information Criterion in Singular Learning Theory." Journal of Machine '
        'Learning Research 11:3571-94.',
    ),
    (
        "Wickham",
        'Wickham, Hadley. 2016. ggplot2: Elegant Graphics for Data Analysis. 2nd ed. New York: '
        'Springer-Verlag.',
    ),
    (
        "Wilson",
        'Wilson, Eli R., and Ellen T. Meiser. 2026. "What\u2019s Authentic to Me, Doesn\u2019t Mean '
        'It\u2019s Authentic to You: Relational Authenticity Work in the American Culinary Field." '
        'Cultural Sociology 20(4):1104-27.',
    ),
    (
        "Wickham",
        'Wickham, Hadley, Mara Averick, Jennifer Bryan, Winston Chang, Lucy D\'Agostino McGowan, '
        'Romain François, Garrett Grolemund, et al. 2019. "Welcome to the tidyverse." Journal of '
        'Open Source Software 4(43):1686.',
    ),
]


def curly_quotes(text):
    """Normalize straight ASCII quotes to curly typography.

    Doubles alternate opening/closing left-to-right. Singles follow the project
    rule: U+2018 opening-only (a straight single that begins a word after a
    space or opening bracket), U+2019 otherwise (apostrophe / closing).
    """
    out = []
    open_double = True
    for ch in text:
        if ch == '"':
            out.append("\u201c" if open_double else "\u201d")
            open_double = not open_double
        else:
            out.append(ch)
    text = "".join(out)

    out = []
    for idx, ch in enumerate(text):
        if ch == "'":
            prev = text[idx - 1] if idx > 0 else " "
            nxt = text[idx + 1] if idx + 1 < len(text) else " "
            if prev in " ([\u201c" and nxt.isalnum():
                out.append("\u2018")
            else:
                out.append("\u2019")
        else:
            out.append(ch)
    return "".join(out)


def sorted_references():
    """Sort by author surname, then year (ASA: alphabetical, chronological within author)."""
    def key(item):
        surname = item[0]
        # extract the year for within-author ordering
        m = re.search(r"\b(19|20)\d{2}\b", item[1])
        year = int(m.group(0)) if m else 0
        return (surname.lower(), year)
    return [curly_quotes(r) for _, r in sorted(REFERENCES, key=key)]


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--docx", help="manuscript docx to append the References section to")
    args = ap.parse_args()

    refs = sorted_references()

    if not args.docx:
        print("## References\n")
        for r in refs:
            print(r)
        return

    import docx
    from docx.shared import Pt

    d = docx.Document(args.docx)
    d.add_paragraph("References", style="Heading 1")
    for r in refs:
        p = d.add_paragraph(r)
        # hanging indent
        pf = p.paragraph_format
        pf.left_indent = Pt(36)
        pf.first_line_indent = Pt(-36)
    d.save(args.docx)
    print(f"appended {len(refs)} references to {args.docx}", file=sys.stderr)


if __name__ == "__main__":
    main()
