import unittest

from hooks.publications import build_publications_markdown
from scripts.sync_doi import citation, normalize_doi


class DoiPublicationsTest(unittest.TestCase):
    doi = "10.1002/smll.76581"
    work = {
        "DOI": doi, "type": "journal-article", "title": ["Example paper"],
        "container-title": ["Small"], "author": [{"given": "Hao", "family": "Ou"}],
        "published-online": {"date-parts": [[2026, 11, 17]]}, "article-number": "e76581",
    }

    def render(self, bib="", **updates):
        record = citation({**self.work, **updates}, self.doi)
        return build_publications_markdown(bib, {self.doi: record})

    def test_online_then_assigned(self):
        early = self.render(volume="n/a")
        self.assertIn("e76581 (2026) (in publication)", early)
        assigned = self.render(volume="23", issue="1", page="12-18",
                               **{"published-print": {"date-parts": [[2027, 1]]}})
        self.assertIn("## 2027", assigned)
        self.assertIn("**23** (1), 12-18 (2027)", assigned)
        self.assertNotIn("(in publication)", assigned)

    def test_overlapping_scholar_entries(self):
        for extra in ("", f",doi={{https://doi.org/{self.doi.upper()}}}"):
            bib = '@article{x,title="Example paper",year={2026}' + extra + '}'
            self.assertEqual(self.render(bib).count("Example paper"), 1)

    def test_doi_input_forms(self):
        for value in (self.doi.upper(), "DOI: " + self.doi, "https://doi.org/" + self.doi,
                      "https://onlinelibrary.wiley.com/doi/" + self.doi):
            self.assertEqual(normalize_doi(value), self.doi)

    def test_mathml_chemical_formula_in_title(self):
        terms = [("Mn", 3), ("Si", 2), ("Te", 6)]
        formula = "\n".join(
            f"<mml:msub> <mml:mi>{symbol}</mml:mi> <mml:mn>{number}</mml:mn> </mml:msub>"
            for symbol, number in terms
        )
        title = f'Magnetoresistance in <mml:math xmlns:mml="http://www.w3.org/1998/Math/MathML"><mml:mrow>{formula}</mml:mrow></mml:math>'
        self.assertIn("Magnetoresistance in Mn₃Si₂Te₆", self.render(title=[title]))
