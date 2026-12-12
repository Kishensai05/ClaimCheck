"""Builds a SYNTHETIC policy-wording PDF for tests and demos.

The insurer, UIN and figures are invented. The structure copies real Indian policy
wordings (sections, numbered clauses, IRDAI 'Excl' codes, repeated header/footer) so the
parser is exercised on realistic layout. Real policy PDFs are used for the actual demo."""

import textwrap
from pathlib import Path

import pymupdf

# (style, text): style is "h1" (section), "h2" (bold clause heading) or "p" (body).
SAMPLE_POLICY: list[tuple[str, str]] = [
    ("h1", "SECTION A: PREAMBLE"),
    (
        "p",
        "This Policy is a contract between the Insured and Demo Health Insurance Ltd. The "
        "Company will pay for expenses incurred on Hospitalisation, subject to the terms, "
        "conditions and exclusions of this Policy and the Sum Insured shown in the Schedule.",
    ),
    ("h1", "SECTION B: DEFINITIONS"),
    (
        "p",
        "2.1 Hospitalisation: means admission in a Hospital for a minimum period of 24 "
        "consecutive In-patient Care hours, except for Day Care Treatment.",
    ),
    (
        "p",
        "2.2 Room Rent: means the amount charged by a Hospital towards room and boarding "
        "expenses and shall include the associated medical expenses.",
    ),
    (
        "p",
        "2.3 Pre-Existing Disease: means any condition, ailment, injury or disease that is "
        "diagnosed by a physician within 36 months prior to the date of commencement of the "
        "policy issued by the insurer.",
    ),
    (
        "p",
        "2.4 Co-payment: means a cost sharing requirement under a health insurance policy "
        "that provides that the policyholder will bear a specified percentage of the "
        "admissible claims amount.",
    ),
    ("h1", "SECTION C: BENEFITS COVERED"),
    ("h2", "3.1 In-patient Hospitalisation"),
    (
        "p",
        "The Company will indemnify Medical Expenses for Hospitalisation of the Insured "
        "Person during the Policy Period, for Illness or Injury, as follows.",
    ),
    (
        "p",
        "3.1.1 Room Rent: Room, boarding and nursing expenses are payable up to 1% of the "
        "Sum Insured per day. Intensive Care Unit (ICU) charges are payable up to 2% of the "
        "Sum Insured per day.",
    ),
    (
        "p",
        "3.1.2 Proportionate Deduction: If the Insured Person occupies a room with a Room "
        "Rent higher than the limit in clause 3.1.1, all Associated Medical Expenses shall "
        "be reduced in the same proportion as the admissible Room Rent bears to the actual "
        "Room Rent. Proportionate deduction shall not apply to pharmacy, consumables, "
        "implants, medical devices and diagnostics, as per IRDAI guidelines.",
    ),
    ("h2", "3.2 Pre and Post Hospitalisation"),
    (
        "p",
        "Medical Expenses incurred during 30 days before the date of admission and 60 days "
        "after discharge are payable, provided the In-patient Hospitalisation claim is "
        "admissible under clause 3.1 of this Policy.",
    ),
    ("h2", "3.3 Day Care Treatment"),
    (
        "p",
        "Medical Expenses for Day Care procedures listed in Annexure I, taken in a Hospital "
        "or Day Care Centre, are payable even when Hospitalisation is less than 24 hours.",
    ),
    ("h2", "3.4 Modern Treatment Methods"),
    (
        "p",
        "Robotic surgeries, stereotactic radio surgeries and oral chemotherapy are covered "
        "up to 50% of the Sum Insured in a Policy Year.",
    ),
    ("h1", "SECTION D: WAITING PERIODS"),
    (
        "p",
        "4.1 Initial Waiting Period: Expenses related to any Illness within the first 30 "
        "days from the first policy commencement date are excluded, except claims arising "
        "due to an Accident.",
    ),
    (
        "p",
        "4.2 Specified Disease Waiting Period: Expenses related to the treatment of the "
        "listed conditions are excluded until the expiry of 24 months of continuous "
        "coverage: cataract, benign prostatic hypertrophy, hernia, hydrocele, joint "
        "replacement unless due to accident, gall bladder stones, sinusitis and piles.",
    ),
    (
        "p",
        "4.3 Pre-Existing Diseases: Expenses related to the treatment of a Pre-Existing "
        "Disease and its direct complications are excluded until the expiry of 36 months "
        "of continuous coverage after the date of inception of the first policy.",
    ),
    ("h1", "SECTION E: EXCLUSIONS"),
    (
        "p",
        "Excl02 Investigation and Evaluation: Expenses related to any admission primarily "
        "for diagnostics and evaluation purposes only are excluded, even if they lead to "
        "no active treatment.",
    ),
    (
        "p",
        "Excl03 Rest Cure, rehabilitation and respite care: Expenses related to any "
        "admission primarily for enforced bed rest and not for receiving treatment.",
    ),
    (
        "p",
        "Excl04 Obesity / Weight Control: Expenses related to surgical treatment of obesity "
        "that does not fulfil all the conditions listed in the policy wording.",
    ),
    (
        "p",
        "Excl08 Cosmetic or plastic surgery: Expenses for cosmetic or plastic surgery or "
        "any treatment to change appearance unless for reconstruction following an "
        "Accident, Burn or Cancer, or as part of medically necessary treatment.",
    ),
    (
        "p",
        "Excl12 Alcoholism, drug or substance abuse: Treatment for alcoholism, drug or "
        "substance abuse or any addictive condition and consequences thereof.",
    ),
    ("h1", "SECTION F: COST SHARING"),
    (
        "p",
        "6.1 Co-payment: A Co-payment of 20% of the admissible claim amount applies to "
        "each claim where the Insured Person is aged 61 years or above at the time of "
        "admission. Co-payment is applied after all other deductions.",
    ),
    (
        "p",
        "6.2 Non-Payable Items: Items listed in Annexure II, such as gloves, toiletries, "
        "registration charges and admission kits, are not payable unless the Optional "
        "Cover for consumables is opted for, as specified in the Schedule.",
    ),
    ("h1", "SECTION G: CLAIM PROCEDURE"),
    (
        "p",
        "7.1 Cashless Claims: Pre-authorisation must be requested at least 72 hours before "
        "a planned admission and within 24 hours of an emergency admission. The Company "
        "shall decide on cashless authorisation within one hour of receiving the request.",
    ),
    (
        "p",
        "7.2 Reimbursement Claims: Documents must be submitted within 30 days of discharge. "
        "The Company shall settle or reject a claim within 15 days of receiving the last "
        "necessary document; if delayed, interest at 2% above the bank rate is payable.",
    ),
    (
        "p",
        "7.3 Grievance Redressal: If the Insured Person is not satisfied with the decision "
        "on a claim, they may write to the Grievance Officer; if unresolved within 14 "
        "days, they may approach the Insurance Ombudsman or the Bima Bharosa portal.",
    ),
]

HEADER = "Demo Health Insurance Ltd. (synthetic sample) | Policy Wording | UIN: DEMO-HLT-0001"
STYLES = {"h1": ("hebo", 12.5, 90), "h2": ("hebo", 10.5, 95), "p": ("helv", 9.5, 105)}


def build_sample_policy(path: str | Path, items=SAMPLE_POLICY, lines_per_page: int = 34) -> Path:
    path = Path(path)
    flat: list[tuple[str, str]] = []
    for style, text in items:
        if style in ("h1", "h2"):
            flat.append(("gap", ""))
        flat += [(style, line) for line in textwrap.wrap(text, STYLES[style][2])]

    pages = [flat[i : i + lines_per_page] for i in range(0, len(flat), lines_per_page)]
    doc = pymupdf.open()
    for n, page_lines in enumerate(pages, 1):
        page = doc.new_page(width=595, height=842)  # A4
        page.insert_text((50, 40), HEADER, fontname="helv", fontsize=7.5)
        y = 80
        for style, line in page_lines:
            if style == "gap":
                y += 6
                continue
            font, size, _ = STYLES[style]
            page.insert_text((50, y), line, fontname=font, fontsize=size)
            y += size + 9
        page.insert_text((270, 810), f"Page {n} of {len(pages)}", fontname="helv", fontsize=7.5)
    path.parent.mkdir(parents=True, exist_ok=True)
    doc.save(path)
    doc.close()
    return path


if __name__ == "__main__":
    print(build_sample_policy("data/samples/sample_policy.pdf"))
