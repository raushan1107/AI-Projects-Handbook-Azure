"""
make_sample_resumes.py - draws three FICTIONAL resumes as PDF files in sample_resumes/.

Run once:  python make_sample_resumes.py
The PDFs are images (like a scanned or photographed resume), so Azure has to read
them with OCR. One uses a two-column design to test reading order.
"""

from pathlib import Path

from PIL import Image, ImageDraw, ImageFont

OUT = Path(__file__).parent / "sample_resumes"
W, H = 1240, 1754                      # A4 at 150 dpi
INK, MUTED, ACCENT = (25, 25, 25), (90, 90, 90), (23, 103, 177)


def font(size: int) -> ImageFont.FreeTypeFont:
    return ImageFont.load_default(size=size)


def wrap(draw, text, fnt, width):
    """Split text into lines that fit the given pixel width."""
    lines, line = [], ""
    for word in text.split():
        trial = f"{line} {word}".strip()
        if draw.textlength(trial, font=fnt) <= width:
            line = trial
        else:
            lines.append(line)
            line = word
    return lines + [line] if line else lines


class Page:
    def __init__(self):
        self.img = Image.new("RGB", (W, H), "white")
        self.d = ImageDraw.Draw(self.img)

    def text(self, x, y, text, size=22, colour=INK, width=1000):
        fnt = font(size)
        for line in wrap(self.d, text, fnt, width):
            self.d.text((x, y), line, font=fnt, fill=colour)
            y += int(size * 1.45)
        return y

    def heading(self, x, y, text, width=1000):
        self.d.text((x, y), text.upper(), font=font(24), fill=ACCENT)
        self.d.line((x, y + 34, x + width, y + 34), fill=ACCENT, width=2)
        return y + 50

    def bullets(self, x, y, items, width=1000, size=21):
        for item in items:
            # A drawn dot: the built-in font has no bullet character
            mid = y + size * 0.6
            self.d.ellipse((x + 4, mid - 4, x + 12, mid + 4), fill=INK)
            y = self.text(x + 24, y, item, size, width=width - 24) + 4
        return y


def one_column(name, contact, summary, sections):
    p = Page()
    y = p.text(110, 90, name, 46)
    y = p.text(110, y + 4, contact, 21, MUTED)
    y = p.text(110, y + 16, summary, 22) + 20
    for title, blocks in sections:
        y = p.heading(110, y, title) + 4
        for head, sub, items in blocks:
            if head:
                y = p.text(110, y, head, 23)
            if sub:
                y = p.text(110, y, sub, 20, MUTED)
            y = p.bullets(130, y + 4, items) + 10
        y += 10
    return p.img


def two_column():
    """A 'designer' resume: sidebar on the left, experience on the right."""
    p = Page()
    p.d.rectangle((0, 0, 400, H), fill=(238, 243, 250))
    y = p.text(50, 90, "Sana Qureshi", 40, width=320)
    y = p.text(50, y + 6, "Frontend Developer", 24, ACCENT, width=320) + 30
    y = p.heading(50, y, "Contact", 300)
    y = p.text(50, y, "sana.qureshi@example.com", 19, width=320)
    y = p.text(50, y, "+91 90000 00003", 19, width=320)
    y = p.text(50, y, "Lucknow, India", 19, width=320)
    y = p.text(50, y, "github.com/sana-builds-demo", 19, width=320) + 30
    y = p.heading(50, y, "Skills", 300)
    y = p.bullets(50, y, ["HTML", "CSS", "JavaScript", "React", "Git", "Figma", "Responsive design", "REST APIs"], 320) + 30
    y = p.heading(50, y, "Education", 300)
    y = p.text(50, y, "BCA, Amity University Lucknow", 20, width=320)
    y = p.text(50, y, "2021 - 2024 · CGPA 8.4", 19, MUTED, width=320) + 30
    y = p.heading(50, y, "Languages", 300)
    p.text(50, y, "English, Hindi, Urdu", 20, width=320)

    y = p.heading(460, 100, "Profile", 680)
    y = p.text(460, y, "Frontend developer who enjoys turning designs into fast, accessible web pages. "
                       "Looking for my first full-time role in a product team.", 22, width=680) + 30
    y = p.heading(460, y, "Experience", 680)
    y = p.text(460, y, "Frontend Intern · PixelCraft Studio, Noida", 23, width=680)
    y = p.text(460, y, "Jan 2024 - Jun 2024", 20, MUTED, width=680)
    y = p.bullets(470, y + 4, ["Built 12 responsive landing pages in React from Figma designs",
                               "Cut page load time by 35% by lazy-loading images",
                               "Fixed accessibility issues so all pages passed Lighthouse audits"], 670) + 24
    y = p.heading(460, y, "Projects", 680)
    y = p.text(460, y, "Recipe Finder (React, REST API)", 23, width=680)
    y = p.bullets(470, y + 4, ["Search app using a public recipe API, with filters and favourites saved in the browser"], 670) + 14
    y = p.text(460, y, "Portfolio website (HTML, CSS, JavaScript)", 23, width=680)
    p.bullets(470, y + 4, ["Personal site with dark mode, hosted on GitHub Pages"], 670)
    return p.img


def main():
    OUT.mkdir(exist_ok=True)
    ananya = one_column(
        "Ananya Iyer",
        "ananya.iyer@example.com  |  +91 90000 00001  |  Chennai, India  |  linkedin.com/in/ananya-iyer-demo",
        "Final-year B.Sc. Statistics student who loves finding stories in data. Comfortable with Excel, SQL and Power BI.",
        [
            ("Education", [("B.Sc. Statistics, Loyola College, Chennai", "2022 - 2025 · 82%", [])]),
            ("Experience", [("Data Analyst Intern, BrightPath Institute", "May 2024 - Jul 2024",
                             ["Cleaned 3 years of admissions data (18,000 rows) in Excel and SQL",
                              "Built a Power BI dashboard that the admissions team now uses every week",
                              "Found that follow-up calls within 48 hours doubled enrolment conversion"])]),
            ("Skills", [("", "", ["Excel (pivot tables, XLOOKUP), SQL (MySQL), Power BI, Python (pandas), Statistics, Communication"])]),
            ("Certifications", [("", "", ["Microsoft Certified: Power BI Data Analyst Associate (PL-300)", "Google Data Analytics Certificate"])]),
        ],
    )
    rohit = one_column(
        "Rohit Mehra",
        "rohit.mehra@example.com  |  +91 90000 00002  |  Jaipur, India",
        "Physics teacher with 6 years of experience, switching to cloud support. "
        "Certified in Azure fundamentals and administration, with hands-on lab projects.",
        [
            ("Experience", [
                ("Physics Teacher, Sunrise Public School, Jaipur", "Jun 2018 - Mar 2024",
                 ["Taught 200+ students a year in classes 11 and 12",
                  "Set up and managed the school's computer lab network and Microsoft 365 accounts",
                  "Trained 15 teachers to use Microsoft Teams during online classes"]),
                ("Cloud Support Trainee (part-time), RR Skillverse Careers", "Apr 2024 - present",
                 ["Resolved 40+ learner tickets about Azure subscriptions and resource groups",
                  "Wrote troubleshooting guides for virtual machine connection issues"])]),
            ("Projects", [("Azure home lab", "", ["Deployed a Linux VM, storage account and virtual network with Azure CLI",
                                                   "Set up cost alerts and role-based access control (RBAC)"])]),
            ("Skills", [("", "", ["Microsoft Azure, Azure CLI, Linux, Networking basics, PowerShell, Microsoft 365, Troubleshooting, Teaching"])]),
            ("Certifications", [("", "", ["AZ-900: Azure Fundamentals", "AZ-104: Azure Administrator Associate"])]),
            ("Education", [("M.Sc. Physics, University of Rajasthan", "2016 · 71%", []),
                           ("B.Ed., University of Rajasthan", "2017", [])]),
        ],
    )
    for name, img in [("ananya-iyer-data-analyst", ananya), ("rohit-mehra-career-switcher", rohit),
                      ("sana-qureshi-two-column", two_column())]:
        img.save(OUT / f"{name}.pdf", "PDF", resolution=150)
        print("wrote", OUT / f"{name}.pdf")


if __name__ == "__main__":
    main()
