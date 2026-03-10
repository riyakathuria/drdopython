from flask import Flask, render_template, request, redirect, url_for, session, flash
from flask_sqlalchemy import SQLAlchemy
from werkzeug.security import generate_password_hash, check_password_hash
from flask import Flask, render_template, send_from_directory, request
from reportlab.platypus import SimpleDocTemplate, Paragraph, Spacer, Table, TableStyle
from reportlab.lib import colors
from reportlab.lib.styles import getSampleStyleSheet
from reportlab.lib import pagesizes
from reportlab.lib.units import inch
import os
from datetime import datetime
app = Flask(__name__)

app.secret_key = "supersecretkey"

app.config['SQLALCHEMY_DATABASE_URI'] = 'sqlite:///users.db'
app.config['SQLALCHEMY_TRACK_MODIFICATIONS'] = False

db = SQLAlchemy(app)

class User(db.Model):
    id = db.Column(db.Integer, primary_key=True)
    username = db.Column(db.String(100), unique=True, nullable=False)
    email = db.Column(db.String(150), unique=True, nullable=False)
    password = db.Column(db.String(200), nullable=False)

# -------------------------------------------------
# CONFIGURATION
# -------------------------------------------------

UPLOAD_FOLDER = "uploads"
FACULTY_FOLDER = os.path.join(UPLOAD_FOLDER, "faculty")
PARTICIPANT_FOLDER = os.path.join(UPLOAD_FOLDER, "participants")
TIMETABLE_FOLDER = os.path.join(UPLOAD_FOLDER, "timetable")

for folder in [UPLOAD_FOLDER, FACULTY_FOLDER, PARTICIPANT_FOLDER, TIMETABLE_FOLDER]:
    if not os.path.exists(folder):
        os.makedirs(folder)

# -------------------------------------------------
# COURSE DATA
# -------------------------------------------------

courses = [
    {
        "id": 2,
        "title": "Readout Electronics for Solid-State Image Sensors",
        "director": "Dr. R.S. Saxena",
        "deputy": "Mrs. Nilima Singh",
    },
    {
        "id": 3,
        "title": "Advanced Piezoelectric Material and Devices",
        "director": "Sh. Manish Kumar Sinha",
        "deputy": "Chirag Sharma",
    },
    {
        "id": 4,
        "title": "Current & Futuristic MEMS Technologies for Defence Applications",
        "director": "Mr. Milap Singh",
        "deputy": "Mr. Amit Kumar Vishwakarma",
    },
    {
        "id": 5,
        "title": "Acoustic Emission Technology: Its Application for Defence and Industries",
        "director": "Sushil Kumar Singh",
        "deputy": "Mr. Amit Kumar",
    },
]

# -------------------------------------------------
# HOME
# -------------------------------------------------

# -------------------------------------------------
# DEFAULT ROUTE (LOGIN FIRST)
# -------------------------------------------------

@app.route("/")
def index():
    return redirect(url_for("login"))

# -------------------------------------------------
# HOME (PROTECTED)
# -------------------------------------------------

@app.route("/home")
def home():
    if "user_id" not in session:
        return redirect(url_for("login"))
    return render_template("home.html", courses=courses)

# -------------------------------------------------
# ENROLLMENT
# -------------------------------------------------

@app.route("/enrollment/<int:courseId>")
def enrollment(courseId):
    course = next((c for c in courses if c["id"] == courseId), None)
    if not course:
        return "Course not found"
    return render_template("EnrollmentOptions.html", course=course)

# -------------------------------------------------
# STATEMENT GENERATOR
# -------------------------------------------------

@app.route("/statement", methods=["GET", "POST"])
def statement():

    items = [
        "Course Material",
        "Honorarium",
        "Hospitality",
        "TA/DA Guest Faculty",
        "TA for Air Move",
        "Certificate and Banner",
        "Misc"
    ]

    if request.method == "POST":

        course_title = request.form.get("courseTitle")
        start_date = request.form.get("startDate")
        end_date = request.form.get("endDate")

        total = 0
        table_data = [["S.No.", "Head", "Amount (Rs.)", "Remarks"]]

        for i, head in enumerate(items):
            amount = float(request.form.get(f"amount_{i}", 0) or 0)
            remarks = request.form.get(f"remarks_{i}")

            total += amount

            table_data.append([
                str(i+1),
                head,
                f"{amount:,.2f}",
                remarks
            ])

        # Create PDF
        file_path = os.path.join("static", "CEP_Statement_of_Case.pdf")
        doc = SimpleDocTemplate(file_path, pagesize=pagesizes.A4)
        elements = []
        styles = getSampleStyleSheet()

        # Title
        elements.append(Paragraph(
            "<b>Statement of Case for approval of funds for conducting CEP at SSPL</b>",
            styles["Title"]
        ))
        elements.append(Spacer(1, 15))

        # Paragraph 1
        para1 = f"""
        SSPL is going to organize a CEP course titled "<b>{course_title}</b>".
        It is a three-day programme scheduled from <b>{start_date}</b> to <b>{end_date}</b>.
        """
        elements.append(Paragraph(para1, styles["Normal"]))
        elements.append(Spacer(1, 12))

        # Paragraph 2
        para2 = """
        Eminent speakers from esteemed institutions have kindly agreed to deliver talks.
        The programme will benefit participants from SSPL and other DRDO labs.
        """
        elements.append(Paragraph(para2, styles["Normal"]))
        elements.append(Spacer(1, 12))

        # Paragraph 3
        para3 = """
        The following is the estimated expenditure for conduct of the course.
        The expenditure includes course material, honorarium, hospitality charges, TA/DA etc.
        """
        elements.append(Paragraph(para3, styles["Normal"]))
        elements.append(Spacer(1, 20))

        elements.append(Paragraph(
            "<b>The detailed breakup and estimated expenditure is as follows:</b>",
            styles["Normal"]
        ))
        elements.append(Spacer(1, 15))

        # Table
        table = Table(table_data, colWidths=[40, 120, 80, 220])
        table.setStyle(TableStyle([
            ("BACKGROUND", (0,0), (-1,0), colors.lightgrey),
            ("GRID", (0,0), (-1,-1), 1, colors.black),
            ("VALIGN", (0,0), (-1,-1), "TOP"),
        ]))

        elements.append(table)
        elements.append(Spacer(1, 20))

        # Total
        elements.append(Paragraph(
            f"<b>Total Estimated Expenditure: Rs. {total:,.2f}</b>",
            styles["Normal"]
        ))
        elements.append(Spacer(1, 25))

        # Approval paragraph
        approval = f"""
        It is requested to provide concurrence and approval as per para 6.5
        of delegation of financial powers for an expenditure of
        <b>Rs. {total:,.2f}</b> for conduct of this CEP.
        """
        elements.append(Paragraph(approval, styles["Normal"]))
        elements.append(Spacer(1, 40))

        # Signatures
        elements.append(Paragraph("Course Director / Dy. Course Director", styles["Normal"]))
        elements.append(Spacer(1, 20))
        elements.append(Paragraph("GD HRD", styles["Normal"]))
        elements.append(Spacer(1, 20))
        elements.append(Paragraph("DIRECTOR", styles["Normal"]))
        elements.append(Spacer(1, 20))
        elements.append(Paragraph("IFA", styles["Normal"]))

        doc.build(elements)

        return send_from_directory("static", "CEP_Statement_of_Case.pdf", as_attachment=True)

    return render_template("statement.html", items=items)
# -------------------------------------------------
# FACULTY UPLOAD
# -------------------------------------------------

@app.route("/upload-faculty", methods=["GET", "POST"])
def upload_faculty():

    if "user_id" not in session:
        return redirect(url_for("login"))

    uploaded_file = None
    error = None

    if request.method == "POST":
        file = request.files.get("facultyFile")

        if file:
            if file.filename.endswith((".xlsx", ".xls")):

                filename = f"{datetime.utcnow().timestamp()}_{file.filename}"
                file_path = os.path.join(FACULTY_FOLDER, filename)
                file.save(file_path)

                new_upload = Upload(
                    filename=filename,
                    filetype="faculty",
                    uploaded_by=session["user_id"]
                )

                db.session.add(new_upload)
                db.session.commit()

                uploaded_file = filename

            else:
                error = "Only Excel files (.xlsx, .xls) allowed."

    return render_template(
        "faculty_upload.html",
        uploaded_file=uploaded_file,
        error=error
    )

# -------------------------------------------------
# PARTICIPANTS UPLOAD
# -------------------------------------------------

@app.route("/upload-participants", methods=["GET", "POST"])
def upload_participants():

    if "user_id" not in session:
        return redirect(url_for("login"))

    uploaded_file = None

    if request.method == "POST":
        file = request.files.get("participantFile")

        if file and file.filename.endswith((".xlsx", ".xls")):

            filename = file.filename
            file_path = os.path.join(PARTICIPANT_FOLDER, filename)
            file.save(file_path)

            # Save to database
            new_upload = Upload(
                filename=filename,
                filetype="participants",
                uploaded_by=session["user_id"]
            )

            db.session.add(new_upload)
            db.session.commit()

            uploaded_file = filename

    return render_template("participants_upload.html", uploaded_file=uploaded_file)

@app.route("/upload-time-table", methods=["GET", "POST"])
def upload_time_table():

    if "user_id" not in session:
        return redirect(url_for("login"))

    uploaded_file = None
    error = None

    if request.method == "POST":
        file = request.files.get("timeTableFile")

        if file:
            if file.filename.endswith(".pdf"):

                filename = f"{datetime.utcnow().timestamp()}_{file.filename}"
                file_path = os.path.join(TIMETABLE_FOLDER, filename)
                file.save(file_path)

                new_upload = Upload(
                    filename=filename,
                    filetype="timetable",
                    uploaded_by=session["user_id"]
                )

                db.session.add(new_upload)
                db.session.commit()

                uploaded_file = filename

            else:
                error = "Only PDF files are allowed."

    return render_template(
        "timetable_upload.html",
        uploaded_file=uploaded_file,
        error=error
    )
# -------------------------------------------------
# HONORARIUM
# -------------------------------------------------

@app.route("/Honorarium")
def Honorarium():
    return render_template("Honorarium.html")

# -------------------------------------------------
# OTHER ROUTES
# -------------------------------------------------

@app.route("/feedback")
def feedback():
    return render_template("feedback.html")

@app.route("/certificate")
def certificate():
    return render_template("certificate.html")

@app.route("/noc")
def noc():
    return render_template("noc.html")

@app.route("/cep-settlement")
def cep_settlement():
    return render_template("cep_settlement.html")




@app.route("/cep-report", methods=["GET", "POST"])
def cep_report():

    if request.method == "POST":

        lab_name = request.form.get("labName")
        title = request.form.get("title")
        start_date = request.form.get("startDate")
        end_date = request.form.get("endDate")
        duration = request.form.get("duration")
        amount_spent = request.form.get("amountSpent")
        amount_sanctioned = request.form.get("amountSanctioned")
        participant_comments = request.form.get("participantComments")
        hrd_comments = request.form.get("hrdHeadComments")

        file_path = os.path.join("static", "CEP_Completion_Report.pdf")
        doc = SimpleDocTemplate(file_path, pagesize=pagesizes.A4)
        elements = []
        styles = getSampleStyleSheet()

        # Title
        elements.append(Paragraph("<b>CEP COMPLETION REPORT</b>", styles["Title"]))
        elements.append(Spacer(1, 12))

        elements.append(Paragraph("To be submitted by HR Head/Course Director", styles["Normal"]))
        elements.append(Spacer(1, 20))

        # Content lines
        content = [
            f"1. Name of the Organizing Lab: {lab_name}",
            f"2. Title of the CEP: {title}",
            f"3. Date: Start Date: {start_date}    End Date: {end_date}    Duration: {duration} Days",
            "4. Expenditure Details:",
            f"   Amount Spent (Rs.): {amount_spent}",
            f"   Amount Sanctioned (Rs.): {amount_sanctioned}",
            "5. List of Participants: Attached as Annexure A",
            "6. Faculty Details: Attached as Annexure B",
            "7. A copy of quiz/written test and analysis/comments enclosed.",
            "8. Feedback:",
            f"   a. Feedback forms received from participants: {participant_comments}",
            f"   b. Comments of the Course Director & HRD Head: {hrd_comments}",
            "9. Schedule (Title of Talk, Session time & speaker details): Attached as Annexure C",
            "* Please ensure copy of course material in soft form for DRONA is enclosed."
        ]

        for line in content:
            elements.append(Paragraph(line, styles["Normal"]))
            elements.append(Spacer(1, 10))

        elements.append(Spacer(1, 30))

        # Signatures
        elements.append(Paragraph("SIGNATURE ______________________", styles["Normal"]))
        elements.append(Spacer(1, 5))
        elements.append(Paragraph("(Course Director)", styles["Normal"]))
        elements.append(Spacer(1, 20))
        elements.append(Paragraph("SIGNATURE ______________________", styles["Normal"]))
        elements.append(Spacer(1, 5))
        elements.append(Paragraph("(Deputy Director)", styles["Normal"]))

        doc.build(elements)

        return send_from_directory("static", "CEP_Completion_Report.pdf", as_attachment=True)

    return render_template("cep_report.html")

@app.route("/expenditure-sheet", methods=["GET", "POST"])
def expenditure_sheet():

    if request.method == "POST":

        total_allotment = request.form.get("totalAllotment")
        expended = request.form.get("expended")
        balance = request.form.get("balance")
        course = request.form.get("course")
        department = request.form.get("department")

        rows = int(request.form.get("rowCount"))

        data = [[
            "Expenditure to be incurred on",
            "S.No.",
            "Bill No.",
            "Date",
            "Name of Firm",
            "Bill Amount",
            "Sanctioned",
            "Remaining"
        ]]

        total_bill = 0
        total_sanctioned = 0
        total_remaining = 0

        for i in range(rows):

            expenditure = request.form.get(f"expenditure_{i}")
            billNo = request.form.get(f"billNo_{i}")
            date = request.form.get(f"date_{i}")
            firm = request.form.get(f"firm_{i}")

            billAmount = float(request.form.get(f"billAmount_{i}") or 0)
            sanctioned = float(request.form.get(f"sanctioned_{i}") or 0)
            remaining = billAmount - sanctioned

            total_bill += billAmount
            total_sanctioned += sanctioned
            total_remaining += remaining

            data.append([
                expenditure,
                str(i+1),
                billNo,
                date,
                firm,
                f"{billAmount:.2f}",
                f"{sanctioned:.2f}",
                f"{remaining:.2f}"
            ])

        # Add total row
        data.append([
            "Total", "", "", "", "",
            f"{total_bill:.2f}",
            f"{total_sanctioned:.2f}",
            f"{total_remaining:.2f}"
        ])

        file_path = os.path.join("static", "Expenditure_Sheet.pdf")
        doc = SimpleDocTemplate(file_path, pagesize=pagesizes.A4)
        elements = []
        styles = getSampleStyleSheet()

        elements.append(Paragraph("<b>EXPENDITURE SHEET</b>", styles["Title"]))
        elements.append(Spacer(1, 12))

        elements.append(Paragraph(f"Amount of Allotment: Rs {total_allotment}", styles["Normal"]))
        elements.append(Paragraph(f"Amount already expended: Rs {expended}", styles["Normal"]))
        elements.append(Paragraph(f"Balance excluding this sheet: Rs {balance}", styles["Normal"]))
        elements.append(Spacer(1, 12))

        elements.append(Paragraph(course, styles["Normal"]))
        elements.append(Paragraph(department, styles["Normal"]))
        elements.append(Spacer(1, 15))

        table = Table(data, repeatRows=1)
        table.setStyle(TableStyle([
            ("BACKGROUND", (0,0), (-1,0), colors.lightblue),
            ("GRID", (0,0), (-1,-1), 1, colors.black),
            ("VALIGN", (0,0), (-1,-1), "TOP"),
            ("ALIGN", (5,1), (-1,-1), "RIGHT"),
        ]))

        elements.append(table)

        doc.build(elements)

        return send_from_directory("static", "Expenditure_Sheet.pdf", as_attachment=True)

    return render_template("expenditure_sheet.html")

@app.route("/download-feedback")
def download_feedback():
    return send_from_directory("static", "feedbackform.pdf", as_attachment=True)


@app.route("/download-certificate")
def download_certificate():
    return send_from_directory("static", "certificate.pdf", as_attachment=True)


@app.route("/download-noc")
def download_noc():
    return send_from_directory("static", "noc-form.pdf", as_attachment=True)


@app.route("/download-honorarium")
def download_honorarium():
    return send_from_directory("static", "Honorarium.pdf", as_attachment=True)

@app.route("/signup", methods=["GET", "POST"])
def signup():
    if request.method == "POST":
        username = request.form.get("username")
        email = request.form.get("email")
        password = generate_password_hash(request.form.get("password"))

        if User.query.filter_by(email=email).first():
            flash("Email already registered!")
            return redirect(url_for("signup"))

        new_user = User(username=username, email=email, password=password)
        db.session.add(new_user)
        db.session.commit()

        flash("Account created successfully! Please login.")
        return redirect(url_for("login"))

    return render_template("signup.html")

@app.route("/login", methods=["GET", "POST"])
def login():
    if request.method == "POST":
        email = request.form.get("email")
        password = request.form.get("password")

        user = User.query.filter_by(email=email).first()

        if user and check_password_hash(user.password, password):
            session["user_id"] = user.id
            session["username"] = user.username
            return redirect(url_for("home"))
        else:
            flash("Invalid email or password")

    return render_template("login.html")

@app.route("/logout")
def logout():
    session.clear()
    return redirect(url_for("login"))

@app.route("/forgot-password", methods=["GET", "POST"])
def forgot_password():
    if request.method == "POST":
        email = request.form.get("email")
        new_password = generate_password_hash(request.form.get("new_password"))

        user = User.query.filter_by(email=email).first()

        if user:
            user.password = new_password
            db.session.commit()
            flash("Password reset successful. Please login.")
            return redirect(url_for("login"))
        else:
            flash("Email not found.")

    return render_template("forgot_password.html")

class Upload(db.Model):
    id = db.Column(db.Integer, primary_key=True)
    filename = db.Column(db.String(200), nullable=False)
    filetype = db.Column(db.String(50), nullable=False)  # faculty / participants / timetable
    uploaded_by = db.Column(db.Integer, db.ForeignKey('user.id'))
    upload_date = db.Column(db.DateTime, server_default=db.func.now())
if __name__ == "__main__":
    app.run(debug=True)