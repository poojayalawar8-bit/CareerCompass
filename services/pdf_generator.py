import io
from reportlab.lib.pagesizes import letter
from reportlab.lib import colors
from reportlab.platypus import SimpleDocTemplate, Paragraph, Spacer, Table, TableStyle, HRFlowable
from reportlab.lib.styles import getSampleStyleSheet, ParagraphStyle
from database.models import RecommendationReport, StudentProfile, User

class PDFReportGenerator:
    """Generates an authorized, downloadable PDF engineering recommendation report."""

    @classmethod
    def generate_report_pdf(cls, report: RecommendationReport, user: User) -> io.BytesIO:
        """Constructs a formatted PDF document in memory and returns a BytesIO buffer."""
        buffer = io.BytesIO()
        doc = SimpleDocTemplate(
            buffer,
            pagesize=letter,
            rightMargin=40,
            leftMargin=40,
            topMargin=40,
            bottomMargin=40
        )

        styles = getSampleStyleSheet()
        
        # Custom styles
        title_style = ParagraphStyle(
            "ReportTitle",
            parent=styles["Title"],
            fontName="Helvetica-Bold",
            fontSize=20,
            leading=24,
            textColor=colors.HexColor("#0f172a"),
            alignment=0
        )
        subtitle_style = ParagraphStyle(
            "ReportSubtitle",
            parent=styles["Normal"],
            fontName="Helvetica",
            fontSize=10,
            leading=14,
            textColor=colors.HexColor("#475569")
        )
        h2_style = ParagraphStyle(
            "SectionH2",
            parent=styles["Heading2"],
            fontName="Helvetica-Bold",
            fontSize=12,
            leading=16,
            textColor=colors.HexColor("#1e293b"),
            spaceBefore=12,
            spaceAfter=6
        )
        body_style = ParagraphStyle(
            "ReportBody",
            parent=styles["Normal"],
            fontName="Helvetica",
            fontSize=9,
            leading=13,
            textColor=colors.HexColor("#334155")
        )
        disclaimer_style = ParagraphStyle(
            "ReportDisclaimer",
            parent=styles["Normal"],
            fontName="Helvetica",
            fontSize=8,
            leading=11,
            textColor=colors.HexColor("#64748b")
        )

        elements = []

        # Header
        elements.append(Paragraph("CareerCompass | Career Readiness & Learning Platform", title_style))
        profile = StudentProfile.query.filter_by(user_id=user.id).first()
        student_name = profile.display_name if profile else "Student"
        date_str = report.created_at.strftime("%B %d, %Y")
        
        elements.append(Paragraph(
            f"<b>Candidate:</b> {student_name} | <b>Candidate ID:</b> {user.pseudonym_id[:8]}... | <b>Issued:</b> {date_str} | <b>Report ID:</b> {report.report_uuid[:8]}",
            subtitle_style
        ))
        elements.append(Spacer(1, 10))
        elements.append(HRFlowable(width="100%", thickness=1.5, color=colors.HexColor("#2563eb"), spaceBefore=5, spaceAfter=15))


        # Overall Assessment Component Scores
        elements.append(Paragraph("Assessment Performance Summary", h2_style))
        comp_data = [
            ["Academic Analysis", "General Aptitude", "Domain Engineering", "Interest Alignment"],
            [f"{report.academic_score}/100", f"{report.aptitude_score}/100", f"{report.domain_score}/100", f"{report.interest_score}/100"]
        ]
        t_comp = Table(comp_data, colWidths=[130, 130, 130, 130])
        t_comp.setStyle(TableStyle([
            ('BACKGROUND', (0, 0), (-1, 0), colors.HexColor("#f1f5f9")),
            ('TEXTCOLOR', (0, 0), (-1, 0), colors.HexColor("#0f172a")),
            ('FONTNAME', (0, 0), (-1, 0), 'Helvetica-Bold'),
            ('FONTSIZE', (0, 0), (-1, -1), 9),
            ('ALIGN', (0, 0), (-1, -1), 'CENTER'),
            ('BOTTOMPADDING', (0, 0), (-1, -1), 6),
            ('TOPPADDING', (0, 0), (-1, -1), 6),
            ('GRID', (0, 0), (-1, -1), 0.5, colors.HexColor("#cbd5e1")),
        ]))
        elements.append(t_comp)
        elements.append(Spacer(1, 12))

        # Recommended Branches Table
        elements.append(Paragraph("Top Recommended Engineering Branches", h2_style))
        branches = report.get_top_branches()
        
        branch_rows = [["Rank", "Branch Code", "Suitability Score", "Status / Match Rating"]]
        for idx, b in enumerate(branches[:5], 1):
            score = b.get("final_score", 0.0)
            rating = "Strong Affinity" if score >= 80 else ("Recommended" if score >= 65 else "Good Alternative")
            branch_rows.append([f"#{idx}", b.get("branch_code", ""), f"{score}/100", rating])

        t_branch = Table(branch_rows, colWidths=[50, 150, 150, 170])
        t_branch.setStyle(TableStyle([
            ('BACKGROUND', (0, 0), (-1, 0), colors.HexColor("#e0e7ff")),
            ('TEXTCOLOR', (0, 0), (-1, 0), colors.HexColor("#1e1b4b")),
            ('FONTNAME', (0, 0), (-1, 0), 'Helvetica-Bold'),
            ('FONTSIZE', (0, 0), (-1, -1), 9),
            ('ALIGN', (0, 0), (-1, -1), 'LEFT'),
            ('GRID', (0, 0), (-1, -1), 0.5, colors.HexColor("#cbd5e1")),
            ('ROWBACKGROUNDS', (0, 1), (-1, -1), [colors.white, colors.HexColor("#f8fafc")]),
            ('TOPPADDING', (0, 0), (-1, -1), 5),
            ('BOTTOMPADDING', (0, 0), (-1, -1), 5),
        ]))
        elements.append(t_branch)
        elements.append(Spacer(1, 12))

        # CSE Specializations
        specs = report.get_top_specializations()
        if specs:
            elements.append(Paragraph("Recommended CSE Specializations & Tracks", h2_style))
            spec_rows = [["Rank", "Specialization Track", "Match Score"]]
            for idx, s in enumerate(specs[:3], 1):
                spec_rows.append([f"#{idx}", s.get("name", s.get("code", "")), f"{s.get('score', 0)}/100"])

            t_spec = Table(spec_rows, colWidths=[50, 320, 150])
            t_spec.setStyle(TableStyle([
                ('BACKGROUND', (0, 0), (-1, 0), colors.HexColor("#f1f5f9")),
                ('FONTNAME', (0, 0), (-1, 0), 'Helvetica-Bold'),
                ('FONTSIZE', (0, 0), (-1, -1), 9),
                ('GRID', (0, 0), (-1, -1), 0.5, colors.HexColor("#cbd5e1")),
                ('TOPPADDING', (0, 0), (-1, -1), 4),
                ('BOTTOMPADDING', (0, 0), (-1, -1), 4),
            ]))
            elements.append(t_spec)
            elements.append(Spacer(1, 12))

        # Explainability & Recommendations
        elements.append(Paragraph("Explainable Recommendation Factors", h2_style))
        explanations = report.get_explanations()
        if explanations and "top_branch" in explanations:
            tb_exp = explanations["top_branch"]
            reasons = tb_exp.get("narrative_reasons", [])
            for r in reasons:
                elements.append(Paragraph(f"• {r}", body_style))
                elements.append(Spacer(1, 3))

        elements.append(Spacer(1, 15))
        elements.append(HRFlowable(width="100%", thickness=0.8, color=colors.HexColor("#94a3b8"), spaceBefore=5, spaceAfter=8))
        
        # Mandatory Ethical & Educational Disclaimer
        disclaimer_text = (
            "<b>Important Educational Guidance Notice:</b> This recommendation report was generated "
            "using transparent multi-criteria academic evaluation, adaptive cognitive aptitude testing, "
            "and interest profiling. Suitability scores are intended exclusively for exploratory career "
            "and study guidance. They do not constitute a formal guarantee of university admission, cutoffs, "
            "placement rates, or career success. Model Engine Version: " + str(report.model_version_used)
        )
        elements.append(Paragraph(disclaimer_text, disclaimer_style))

        doc.build(elements)
        buffer.seek(0)
        return buffer
