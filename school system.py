from flask import Flask, render_template_string, request, redirect, url_for, session, flash
from flask_sqlalchemy import SQLAlchemy
from datetime import date
import os

app = Flask(__name__)
app.config['SQLALCHEMY_DATABASE_URI'] = 'sqlite:///school.db'
app.config['SQLALCHEMY_TRACK_MODIFICATIONS'] = False
app.secret_key = os.urandom(24)

db = SQLAlchemy(app)

# -----------------
# Models
# -----------------
class User(db.Model):
    id = db.Column(db.Integer, primary_key=True)
    username = db.Column(db.String(80), unique=True, nullable=False)
    password = db.Column(db.String(120), nullable=False)
    role = db.Column(db.String(20), nullable=False)  # 'teacher','secretary','headmaster'

class AcademicYear(db.Model):
    id = db.Column(db.Integer, primary_key=True)
    year_name = db.Column(db.String(20), nullable=False)
    is_active = db.Column(db.Boolean, default=False)

class ClassModel(db.Model):
    id = db.Column(db.Integer, primary_key=True)
    class_name = db.Column(db.String(50), nullable=False)
    level_order = db.Column(db.Integer, nullable=False)

class ClassAssignment(db.Model):
    id = db.Column(db.Integer, primary_key=True)
    class_id = db.Column(db.Integer, db.ForeignKey('class_model.id'))
    teacher_id = db.Column(db.Integer, db.ForeignKey('user.id'))
    academic_year_id = db.Column(db.Integer, db.ForeignKey('academic_year.id'))
    date_assigned = db.Column(db.Date, default=date.today)

class Student(db.Model):
    id = db.Column(db.Integer, primary_key=True)
    name = db.Column(db.String(200), nullable=False)
    gender = db.Column(db.String(20))
    admission_no = db.Column(db.String(50))
    class_id = db.Column(db.Integer, db.ForeignKey('class_model.id'))
    academic_year_id = db.Column(db.Integer, db.ForeignKey('academic_year.id'))
    added_by = db.Column(db.Integer, db.ForeignKey('user.id'))
    promoted_to = db.Column(db.Integer, db.ForeignKey('class_model.id'), nullable=True)
    promotion_status = db.Column(db.String(20), default='Pending')  # Promote, Repeat
    graduated = db.Column(db.Boolean, default=False)
    active = db.Column(db.Boolean, default=True)
    remarks = db.Column(db.Text, nullable=True)

class Subject(db.Model):
    id = db.Column(db.Integer, primary_key=True)
    name = db.Column(db.String(100), nullable=False)

class Mark(db.Model):
    id = db.Column(db.Integer, primary_key=True)
    student_id = db.Column(db.Integer, db.ForeignKey('student.id'))
    subject_id = db.Column(db.Integer, db.ForeignKey('subject.id'))
    teacher_id = db.Column(db.Integer, db.ForeignKey('user.id'))
    academic_year_id = db.Column(db.Integer, db.ForeignKey('academic_year.id'))
    class_test_1 = db.Column(db.Float, default=0)
    class_test_2 = db.Column(db.Float, default=0)
    project_work = db.Column(db.Float, default=0)
    group_work = db.Column(db.Float, default=0)
    exam = db.Column(db.Float, default=0)

    student = db.relationship('Student')
    subject = db.relationship('Subject')
    teacher = db.relationship('User')

    @property
    def class_score(self):
        return self.class_test_1 + self.class_test_2 + self.project_work + self.group_work

    @property
    def total(self):
        return self.class_score + self.exam

class Attendance(db.Model):
    id = db.Column(db.Integer, primary_key=True)
    student_id = db.Column(db.Integer, db.ForeignKey('student.id'))
    date = db.Column(db.Date, default=date.today)
    status = db.Column(db.String(20))
    teacher_id = db.Column(db.Integer, db.ForeignKey('user.id'))
    academic_year_id = db.Column(db.Integer, db.ForeignKey('academic_year.id'))

    student = db.relationship('Student')
    teacher = db.relationship('User')

class Fee(db.Model):
    id = db.Column(db.Integer, primary_key=True)
    student_id = db.Column(db.Integer, db.ForeignKey('student.id'))
    owed = db.Column(db.Float, default=0)
    next_term = db.Column(db.Float, default=0)
    student = db.relationship('Student')

# -----------------
# Helpers
# -----------------
def current_year():
    return AcademicYear.query.filter_by(is_active=True).first()

def get_current_user():
    if 'user_id' not in session:
        return None
    return User.query.get(session['user_id'])

def suggest_next_class(class_id):
    c = ClassModel.query.get(class_id)
    if not c:
        return None
    return ClassModel.query.filter_by(level_order=c.level_order+1).first()

# -----------------
# Routes: Login/Logout
# -----------------
@app.route('/')
def index():
    if 'user_id' in session:
        user = get_current_user()
        if user.role == 'teacher':
            return redirect(url_for('teacher_dashboard'))
        elif user.role == 'secretary':
            return redirect(url_for('secretary_dashboard'))
        else:
            return redirect(url_for('headmaster_dashboard'))
    return render_template_string('''
        <h2>School System</h2>
        <p><a href="/login">Login</a> or <a href="/init_sample">Initialize sample data</a></p>
    ''')

@app.route('/login', methods=['GET','POST'])
def login():
    if request.method=='POST':
        username = request.form['username']
        password = request.form['password']
        user = User.query.filter_by(username=username,password=password).first()
        if user:
            session['user_id'] = user.id
            flash('Logged in','success')
            return redirect(url_for('index'))
        flash('Invalid credentials','danger')
    return render_template_string('''
        <h2>Login</h2>
        <form method="post">
            Username: <input name="username"><br>
            Password: <input type="password" name="password"><br>
            <button type="submit">Login</button>
        </form>
    ''')

@app.route('/logout')
def logout():
    session.pop('user_id', None)
    flash('Logged out','info')
    return redirect(url_for('index'))

# -----------------
# Teacher Dashboard
# -----------------
@app.route('/teacher')
def teacher_dashboard():
    user = get_current_user()
    if not user or user.role!='teacher':
        flash('Unauthorized','danger')
        return redirect(url_for('login'))
    year = current_year()
    assignment = ClassAssignment.query.filter_by(teacher_id=user.id, academic_year_id=year.id).first()
    if not assignment:
        return "<h3>No class assigned for active year</h3><p><a href='/logout'>Logout</a></p>"
    class_obj = ClassModel.query.get(assignment.class_id)
    students = Student.query.filter_by(class_id=class_obj.id, academic_year_id=year.id, active=True).all()
    return render_template_string('''
        <h2>Teacher: {{user.username}}</h2>
        <h3>Class: {{class_obj.class_name}}</h3>
        <a href="/teacher/add_student">Add Student</a> | <a href="/logout">Logout</a>
        <table border=1>
        <tr><th>Name</th><th>Admission No</th><th>Remarks</th><th>Actions</th></tr>
        {% for s in students %}
        <tr>
            <td>{{s.name}}</td>
            <td>{{s.admission_no}}</td>
            <td>{{s.remarks}}</td>
            <td>
                <a href="/teacher/delete_student/{{s.id}}">Delete</a> |
                <a href="/teacher/marks/{{s.id}}">Marks</a> |
                <a href="/teacher/attendance/{{s.id}}">Attendance</a> |
                <a href="/teacher/promote_repeat/{{s.id}}">Promote/Repeat</a>
            </td>
        </tr>
        {% endfor %}
        </table>
    ''', user=user, class_obj=class_obj, students=students)

# Add/Delete Student
@app.route('/teacher/add_student', methods=['GET','POST'])
def add_student():
    user = get_current_user()
    if not user or user.role!='teacher':
        return redirect(url_for('login'))
    year = current_year()
    assignment = ClassAssignment.query.filter_by(teacher_id=user.id, academic_year_id=year.id).first()
    if request.method=='POST':
        name = request.form['name']
        admission_no = request.form['admission_no']
        gender = request.form['gender']
        s = Student(name=name, admission_no=admission_no, gender=gender, class_id=assignment.class_id, academic_year_id=year.id, added_by=user.id)
        db.session.add(s)
        db.session.commit()
        return redirect(url_for('teacher_dashboard'))
    return render_template_string('''
        <h3>Add Student</h3>
        <form method="post">
            Name: <input name="name"><br>
            Admission No: <input name="admission_no"><br>
            Gender: <select name="gender"><option>M</option><option>F</option></select><br>
            <button type="submit">Add</button>
        </form>
    ''')

@app.route('/teacher/delete_student/<int:student_id>')
def delete_student(student_id):
    user = get_current_user()
    if not user or user.role!='teacher':
        return redirect(url_for('login'))
    s = Student.query.get(student_id)
    if s:
        s.active=False
        db.session.commit()
    return redirect(url_for('teacher_dashboard'))

# Teacher Promote/Repeat
@app.route('/teacher/promote_repeat/<int:student_id>', methods=['GET','POST'])
def promote_repeat(student_id):
    user = get_current_user()
    if not user or user.role!='teacher':
        return redirect(url_for('login'))
    student = Student.query.get(student_id)
    if request.method=='POST':
        decision = request.form.get('decision')
        student.promotion_status = decision
        if decision=='Promote':
            next_class = suggest_next_class(student.class_id)
            if next_class:
                student.promoted_to = next_class.id
        db.session.commit()
        return redirect(url_for('teacher_dashboard'))
    return render_template_string('''
        <h3>Promote/Repeat: {{student.name}}</h3>
        <form method="post">
            <select name="decision">
                <option value="Promote">Promote</option>
                <option value="Repeat">Repeat</option>
            </select>
            <button type="submit">Submit</button>
        </form>
    ''', student=student)

# Teacher Attendance
@app.route('/teacher/attendance/<int:student_id>', methods=['GET','POST'])
def teacher_attendance(student_id):
    user = get_current_user()
    if not user or user.role != 'teacher':
        return redirect(url_for('login'))
    year = current_year()
    student = Student.query.get(student_id)
    if request.method=='POST':
        status = request.form.get('status')
        record = Attendance.query.filter_by(student_id=student_id, date=date.today(), academic_year_id=year.id).first()
        if not record:
            record = Attendance(student_id=student_id, teacher_id=user.id, academic_year_id=year.id, status=status)
            db.session.add(record)
        else:
            record.status = status
        db.session.commit()
        return redirect(url_for('teacher_dashboard'))
    records = Attendance.query.filter_by(student_id=student_id, academic_year_id=year.id).all()
    return render_template_string('''
        <h2>Attendance for {{student.name}}</h2>
        <form method="post">
            <label><input type="radio" name="status" value="Present"> Present</label>
            <label><input type="radio" name="status" value="Absent"> Absent</label>
            <button type="submit">Submit</button>
        </form>
        <h3>Previous Records</h3>
        <table border=1>
            <tr><th>Date</th><th>Status</th></tr>
            {% for a in records %}
            <tr><td>{{a.date}}</td><td>{{a.status}}</td></tr>
            {% endfor %}
        </table>
        <p><a href="/teacher">Back to Dashboard</a></p>
    ''', student=student, records=records)

# -----------------
# Teacher Marks Route (with detailed components)
# -----------------
@app.route('/teacher/marks/<int:class_id>', methods=['GET', 'POST'])
def teacher_marks(class_id):
    user = get_current_user()
    if not user or user.role != 'teacher':
        return redirect(url_for('login'))
    year = current_year()
    class_obj = ClassModel.query.get(class_id)
    students = Student.query.filter_by(class_id=class_id, academic_year_id=year.id, active=True).all()
    subjects = Subject.query.all()

    if request.method == 'POST':
        for s in students:
            for subj in subjects:
                project_work = float(request.form.get(f'project_work_{s.id}_{subj.id}', 0))
                group_work = float(request.form.get(f'group_work_{s.id}_{subj.id}', 0))
                class_test1 = float(request.form.get(f'class_test1_{s.id}_{subj.id}', 0))
                class_test2 = float(request.form.get(f'class_test2_{s.id}_{subj.id}', 0))
                exam = float(request.form.get(f'exam_{s.id}_{subj.id}', 0))
                class_score = project_work + group_work + class_test1 + class_test2
                total = class_score + exam

                mark = Mark.query.filter_by(student_id=s.id, subject_id=subj.id, academic_year_id=year.id).first()
                if not mark:
                    mark = Mark(student_id=s.id, subject_id=subj.id, academic_year_id=year.id)
                mark.project_work = project_work
                mark.group_work = group_work
                mark.class_test1 = class_test1
                mark.class_test2 = class_test2
                mark.class_score = class_score
                mark.exam = exam
                mark.total = total
                db.session.add(mark)
        db.session.commit()
        flash("Marks saved successfully!", "success")

    return render_template_string('''
        <h2>Enter Marks - {{class_obj.class_name}}</h2>
        <form method="POST">
            <table border="1" cellpadding="5">
                <tr>
                    <th rowspan="2">Student</th>
                    {% for subj in subjects %}
                        <th colspan="7">{{ subj.name }}</th>
                    {% endfor %}
                </tr>
                <tr>
                    {% for subj in subjects %}
                        <th>Project Work</th>
                        <th>Group Work</th>
                        <th>Class Test 1</th>
                        <th>Class Test 2</th>
                        <th>Class Score</th>
                        <th>Exam</th>
                        <th>Total</th>
                    {% endfor %}
                </tr>
                {% for s in students %}
                <tr>
                    <td>{{ s.name }}</td>
                    {% for subj in subjects %}
                        {% set mark = Mark.query.filter_by(student_id=s.id, subject_id=subj.id, academic_year_id=year.id).first() %}
                        {% set pw = mark.project_work if mark else 0 %}
                        {% set gw = mark.group_work if mark else 0 %}
                        {% set t1 = mark.class_test1 if mark else 0 %}
                        {% set t2 = mark.class_test2 if mark else 0 %}
                        {% set cs = mark.class_score if mark else 0 %}
                        {% set ex = mark.exam if mark else 0 %}
                        {% set tot = mark.total if mark else 0 %}
                        <td><input type="number" step="0.01" name="project_work_{{s.id}}_{{subj.id}}" value="{{pw}}"></td>
                        <td><input type="number" step="0.01" name="group_work_{{s.id}}_{{subj.id}}" value="{{gw}}"></td>
                        <td><input type="number" step="0.01" name="class_test1_{{s.id}}_{{subj.id}}" value="{{t1}}"></td>
                        <td><input type="number" step="0.01" name="class_test2_{{s.id}}_{{subj.id}}" value="{{t2}}"></td>
                        <td>{{cs}}</td>
                        <td><input type="number" step="0.01" name="exam_{{s.id}}_{{subj.id}}" value="{{ex}}"></td>
                        <td>{{tot}}</td>
                    {% endfor %}
                </tr>
                {% endfor %}
            </table>
            <br>
            <button type="submit">Save Marks</button>
        </form>
        <p><a href="/teacher/class/{{class_obj.id}}">⬅ Back to Class</a></p>
    ''', class_obj=class_obj, students=students, subjects=subjects, year=year, Mark=Mark)



# -----------------
# Secretary Dashboard
# -----------------
@app.route('/secretary')
def secretary_dashboard():
    user = get_current_user()
    if not user or user.role!='secretary':
        return redirect(url_for('login'))
    year = current_year()
    classes = ClassModel.query.order_by(ClassModel.level_order).all()
    return render_template_string('''
        <h2>Secretary: {{user.username}}</h2>
        <h3>Active Year: {{year.year_name}}</h3>
        <ul>
        {% for c in classes %}
            <li><a href="/secretary/class/{{c.id}}">{{c.class_name}}</a></li>
        {% endfor %}
        </ul>
        <p><a href="/secretary/add_teacher">Add Teacher</a></p>
        <p><a href="/logout">Logout</a></p>
    ''', user=user, classes=classes, year=year)

# Secretary Add Teacher
@app.route('/secretary/add_teacher', methods=['GET','POST'])
def add_teacher():
    user = get_current_user()
    if not user or user.role!='secretary':
        return redirect(url_for('login'))
    if request.method=='POST':
        username = request.form['username']
        password = request.form['password']
        u = User(username=username,password=password,role='teacher')
        db.session.add(u)
        db.session.commit()
        flash('Teacher added successfully','success')
        return redirect(url_for('secretary_dashboard'))
    return render_template_string('''
        <h3>Add Teacher</h3>
        <form method="post">
            Username: <input name="username"><br>
            Password: <input name="password"><br>
            <button type="submit">Add</button>
        </form>
    ''')

# Secretary Assign Class
@app.route('/secretary/assign_class', methods=['GET','POST'])
def assign_class():
    user = get_current_user()
    if not user or user.role!='secretary':
        return redirect(url_for('login'))
    teachers = User.query.filter_by(role='teacher').all()
    classes = ClassModel.query.all()
    year = current_year()
    if request.method=='POST':
        teacher_id = request.form.get('teacher_id')
        class_id = request.form.get('class_id')
        assignment = ClassAssignment(teacher_id=teacher_id, class_id=class_id, academic_year_id=year.id)
        db.session.add(assignment)
        db.session.commit()
        flash('Class assigned','success')
        return redirect(url_for('secretary_dashboard'))
    return render_template_string('''
        <h3>Assign Class</h3>
        <form method="post">
            Teacher: <select name="teacher_id">{% for t in teachers %}<option value="{{t.id}}">{{t.username}}</option>{% endfor %}</select><br>
            Class: <select name="class_id">{% for c in classes %}<option value="{{c.id}}">{{c.class_name}}</option>{% endfor %}</select><br>
            <button type="submit">Assign</button>
        </form>
    ''', teachers=teachers, classes=classes)

# Secretary Class View
@app.route('/secretary/class/<int:class_id>')
def secretary_class_view(class_id):
    user = get_current_user()
    if not user or user.role!='secretary':
        return redirect(url_for('login'))
    year = current_year()
    class_obj = ClassModel.query.get(class_id)
    students = Student.query.filter_by(class_id=class_id, academic_year_id=year.id, active=True).all()
    return render_template_string('''
        <h3>Class: {{class_obj.class_name}}</h3>
        <table border=1>
        <tr><th>Name</th><th>Admission No</th><th>Remarks</th><th>Fees</th><th>Marks</th><th>Attendance</th><th>Print</th></tr>
        {% for s in students %}
        <tr>
        <td>{{s.name}}</td>
        <td>{{s.admission_no}}</td>
        <td>{{s.remarks}}</td>
        <td><a href="/secretary/fees/{{s.id}}">Enter/Update Fees</a></td>
        <td><a href="/secretary/marks/{{s.id}}">View Marks</a></td>
        <td><a href="/secretary/attendance/{{s.id}}">View Attendance</a></td>
        <td><a href="/secretary/print_student/{{s.id}}">Print</a></td>
        </tr>
        {% endfor %}
        </table>
        <p><a href="/secretary">Back to Dashboard</a></p>
    ''', class_obj=class_obj, students=students)

# Secretary Fees Route
@app.route('/secretary/fees/<int:student_id>', methods=['GET','POST'])
def secretary_fees(student_id):
    user = get_current_user()
    if not user or user.role!='secretary':
        return redirect(url_for('login'))
    student = Student.query.get(student_id)
    fee = Fee.query.filter_by(student_id=student_id).first()
    if request.method=='POST':
        owed = float(request.form.get('owed') or 0)
        next_term = float(request.form.get('next_term') or 0)
        if not fee:
            fee = Fee(student_id=student_id, owed=owed, next_term=next_term)
            db.session.add(fee)
        else:
            fee.owed = owed
            fee.next_term = next_term
        db.session.commit()
        return redirect(url_for('secretary_class_view', class_id=student.class_id))
    return render_template_string('''
        <h3>Fees for {{student.name}}</h3>
        <form method="post">
            Fees Owed: <input name="owed" value="{{fee.owed if fee else 0}}"><br>
            Next Term Fees: <input name="next_term" value="{{fee.next_term if fee else 0}}"><br>
            <button type="submit">Save</button>
        </form>
        <p><a href="/secretary/class/{{student.class_id}}">Back to Class</a></p>
    ''', student=student, fee=fee)

# Secretary Print Student
@app.route('/secretary/print_student/<int:student_id>')
def secretary_print_student(student_id):
    student = Student.query.get(student_id)
    year = current_year()
    marks = Mark.query.filter_by(student_id=student_id, academic_year_id=year.id).all()
    attendance = Attendance.query.filter_by(student_id=student_id, academic_year_id=year.id).all()
    total_days = len(attendance)
    fee = Fee.query.filter_by(student_id=student_id).first()
    return render_template_string('''
        <h2>Student Result: {{student.name}}</h2>
        <p>Total Days in School: {{total_days}}</p>
        <p>Fees Owed: {{fee.owed if fee else 0}}, Next Term Fees: {{fee.next_term if fee else 0}}</p>
        <table border=1>
            <tr><th>Subject</th><th>Class Score</th><th>Exam</th><th>Total</th></tr>
            {% for m in marks %}
            <tr>
                <td>{{m.subject.name}}</td>
                <td>{{m.class_score}}</td>
                <td>{{m.exam}}</td>
                <td>{{m.total}}</td>
            </tr>
            {% endfor %}
        </table>
        <p><a href="/secretary/class/{{student.class_id}}">Back to Class</a></p>
    ''', student=student, marks=marks, total_days=total_days, fee=fee)

# -----------------
# Headmaster Dashboard
# -----------------
@app.route('/headmaster')
def headmaster_dashboard():
    user = get_current_user()
    if not user or user.role!='headmaster':
        return redirect(url_for('login'))
    year = current_year()
    classes = ClassModel.query.order_by(ClassModel.level_order).all()
    return render_template_string('''
        <h2>Headmaster Dashboard</h2>
        <ul>
        {% for c in classes %}
            <li><a href="/headmaster/class/{{c.id}}">{{c.class_name}}</a></li>
        {% endfor %}
        </ul>
        <p><a href="/logout">Logout</a></p>
    ''', classes=classes)

@app.route('/headmaster/class/<int:class_id>')
def headmaster_class_view(class_id):
    user = get_current_user()
    if not user or user.role!='headmaster':
        return redirect(url_for('login'))
    year = current_year()
    class_obj = ClassModel.query.get(class_id)
    students = Student.query.filter_by(class_id=class_id, academic_year_id=year.id, active=True).all()
    return render_template_string('''
        <h3>Class: {{class_obj.class_name}}</h3>
        <table border=1>
        <tr><th>Name</th><th>Admission No</th><th>Class Score</th><th>Exam</th><th>Total</th></tr>
        {% for s in students %}
        <tr>
            <td>{{s.name}}</td>
            <td>{{s.admission_no}}</td>
            <td>{{s.total if s.marks else ''}}</td>
            <td></td>
            <td></td>
        </tr>
        {% endfor %}
        </table>
        <p><a href="/headmaster">Back to Dashboard</a></p>
    ''', class_obj=class_obj, students=students)

# -----------------
# Initialize Sample Data
# -----------------
@app.route('/init_sample')
def init_sample():
    # Academic year
    if not AcademicYear.query.first():
        year = AcademicYear(year_name="2025/2026", is_active=True)
        db.session.add(year)
        db.session.commit()
    # Users
    if not User.query.first():
        db.session.add_all([
            User(username="teacher1", password="pass", role="teacher"),
            User(username="teacher2", password="pass", role="teacher"),
            User(username="secretary", password="pass", role="secretary"),
            User(username="headmaster", password="pass", role="headmaster"),
        ])
        db.session.commit()
    # Classes
    if not ClassModel.query.first():
        db.session.add_all([
            ClassModel(class_name="Grade 1", level_order=1),
            ClassModel(class_name="Grade 2", level_order=2),
            ClassModel(class_name="Grade 3", level_order=3)
        ])
        db.session.commit()
    flash("Sample data initialized. Log in with username/password: teacher1/pass, teacher2/pass, secretary/pass, headmaster/pass","success")
    return redirect(url_for('index'))

# -----------------
# Run
# -----------------
if __name__ == "__main__":
    with app.app_context():
        db.create_all()
    app.run(debug=True)









