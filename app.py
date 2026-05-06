import os
import csv
import io
import json
from datetime import datetime, date, timedelta
from flask import (
    Flask, render_template, request, redirect, url_for,
    session, flash, make_response
)
from flask_sqlalchemy import SQLAlchemy
from functools import wraps

app = Flask(__name__)
app.secret_key = os.environ.get('SECRET_KEY', 'labtrack-secret-2024')

DATABASE_URL = os.environ.get('DATABASE_URL', 'sqlite:///labtrack.db')
if DATABASE_URL.startswith('postgres://'):
    DATABASE_URL = DATABASE_URL.replace('postgres://', 'postgresql://', 1)

app.config['SQLALCHEMY_DATABASE_URI'] = DATABASE_URL
app.config['SQLALCHEMY_TRACK_MODIFICATIONS'] = False

db = SQLAlchemy(app)

ADMIN_USERNAME = os.environ.get('ADMIN_USERNAME', 'admin')
ADMIN_PASSWORD = os.environ.get('ADMIN_PASSWORD', 'labadmin2024')

DEFAULT_LABS = ['Characterization Lab', 'Analytic Chemistry Lab', 'Microbiology Lab']


# ── Models ────────────────────────────────────────────────────────────────────

class Trainee(db.Model):
    __tablename__ = 'trainees'
    id            = db.Column(db.Integer, primary_key=True)
    trainee_id    = db.Column(db.String(50), unique=True, nullable=False)
    trainee_name  = db.Column(db.String(120), nullable=False)
    laboratory    = db.Column(db.String(100), nullable=False)
    supervisor    = db.Column(db.String(120), nullable=False)
    status        = db.Column(db.String(20), default='Active')
    created_at    = db.Column(db.DateTime, default=datetime.utcnow)
    records       = db.relationship('AttendanceRecord', backref='trainee', lazy=True)

    def total_hours(self):
        return sum(r.total_hours or 0 for r in self.records if r.total_hours)

    def total_days(self):
        return len([r for r in self.records if r.check_out is not None])

    def last_attendance(self):
        done = [r for r in self.records if r.check_out]
        return max(done, key=lambda r: r.check_in).check_in.date() if done else None

    def start_date(self):
        return min(r.check_in for r in self.records).date() if self.records else None

    def hours_display(self):
        mins = int(self.total_hours() * 60)
        return f"{mins // 60:02d}:{mins % 60:02d}"

    def status_label(self, min_hours, min_days):
        if self.status == 'Withdrawn':
            return 'Withdrawn'
        if self.total_hours() >= min_hours and self.total_days() >= min_days:
            return 'Completed Minimum'
        return 'Below Minimum'


class AttendanceRecord(db.Model):
    __tablename__ = 'attendance_records'
    id                 = db.Column(db.Integer, primary_key=True)
    trainee_id         = db.Column(db.String(50), db.ForeignKey('trainees.trainee_id'), nullable=False)
    check_in           = db.Column(db.DateTime, nullable=False)
    check_out          = db.Column(db.DateTime)
    total_hours        = db.Column(db.Float)
    daily_task_summary = db.Column(db.Text)

    def daily_hours_display(self):
        if self.total_hours is None:
            return '--:--'
        mins = int(self.total_hours * 60)
        return f"{mins // 60:02d}:{mins % 60:02d}"

    def status(self):
        return 'Completed' if self.check_out else 'Open Check-in'


class Setting(db.Model):
    __tablename__ = 'settings'
    setting_key   = db.Column(db.String(100), primary_key=True)
    setting_value = db.Column(db.Text, nullable=False)


# ── Setting helpers ───────────────────────────────────────────────────────────

def get_setting(key, default=''):
    s = Setting.query.get(key)
    return s.setting_value if s else str(default)

def set_setting(key, value):
    s = Setting.query.get(key)
    if s:
        s.setting_value = str(value)
    else:
        db.session.add(Setting(setting_key=key, setting_value=str(value)))

def get_num(key, default):
    try:
        return float(get_setting(key, default))
    except Exception:
        return float(default)

def get_labs():
    raw = get_setting('laboratories', '')
    if raw:
        try:
            labs = json.loads(raw)
            if labs:
                return labs
        except Exception:
            pass
    return DEFAULT_LABS

def get_theme():
    mode   = get_setting('theme_mode', 'dark')
    accent = get_setting('theme_accent', '#17c3b2')
    return {'mode': mode, 'accent': accent}

def init_settings():
    defaults = {
        'min_hours':       '160',
        'min_days':        '20',
        'system_name':     'LabTrack',
        'laboratories':    json.dumps(DEFAULT_LABS),
        'theme_mode':      'dark',
        'theme_accent':    '#17c3b2',
        'status_active':   'Active',
        'status_withdrawn':'Withdrawn',
        'status_completed':'Completed Minimum',
        'status_below':    'Below Minimum',
    }
    for k, v in defaults.items():
        if not Setting.query.get(k):
            db.session.add(Setting(setting_key=k, setting_value=v))
    db.session.commit()


@app.context_processor
def inject_globals():
    return dict(
        theme=get_theme(),
        system_name=get_setting('system_name', 'Laboratory Training Attendance System')
    )


# ── Auth ──────────────────────────────────────────────────────────────────────

def admin_required(f):
    @wraps(f)
    def decorated(*args, **kwargs):
        if not session.get('admin_logged_in'):
            return redirect(url_for('admin_login'))
        return f(*args, **kwargs)
    return decorated





# ── Trainee routes ────────────────────────────────────────────────────────────

@app.route('/', methods=['GET', 'POST'])
def index():
    if request.method == 'POST':
        tid = request.form.get('trainee_id', '').strip()
        trainee = Trainee.query.filter_by(trainee_id=tid).first()
        if trainee:
            session['trainee_id'] = tid
            return redirect(url_for('trainee_dashboard'))
        flash('Trainee ID not found. Please check your ID and try again.', 'error')
    return render_template('login.html')


@app.route('/logout')
def logout():
    session.pop('trainee_id', None)
    return redirect(url_for('index'))


@app.route('/dashboard')
def trainee_dashboard():
    tid = session.get('trainee_id')
    if not tid:
        return redirect(url_for('index'))
    trainee = Trainee.query.filter_by(trainee_id=tid).first()
    if not trainee:
        session.pop('trainee_id', None)
        return redirect(url_for('index'))
    open_record = AttendanceRecord.query.filter_by(trainee_id=tid, check_out=None)\
        .order_by(AttendanceRecord.check_in.desc()).first()
    last_record = AttendanceRecord.query.filter_by(trainee_id=tid)\
        .filter(AttendanceRecord.check_out.isnot(None))\
        .order_by(AttendanceRecord.check_in.desc()).first()
    return render_template('dashboard.html',
        trainee=trainee, open_record=open_record,
        last_record=last_record, now=datetime.now())


@app.route('/checkin', methods=['POST'])
def checkin():
    tid = session.get('trainee_id')
    if not tid:
        return redirect(url_for('index'))
    if AttendanceRecord.query.filter_by(trainee_id=tid, check_out=None).first():
        flash('You already have an open check-in. Please check out first.', 'warning')
        return redirect(url_for('trainee_dashboard'))
    db.session.add(AttendanceRecord(trainee_id=tid, check_in=datetime.now()))
    db.session.commit()
    flash('Checked in successfully!', 'success')
    return redirect(url_for('trainee_dashboard'))


@app.route('/checkout', methods=['POST'])
def checkout():
    tid = session.get('trainee_id')
    if not tid:
        return redirect(url_for('index'))
    task_summary = request.form.get('task_summary', '').strip()
    rec = AttendanceRecord.query.filter_by(trainee_id=tid, check_out=None).first()
    if not rec:
        flash('No open check-in found. Please check in first.', 'warning')
        return redirect(url_for('trainee_dashboard'))
    now = datetime.now()
    rec.check_out = now
    rec.total_hours = round((now - rec.check_in).total_seconds() / 3600, 4)
    rec.daily_task_summary = task_summary
    db.session.commit()
    flash('Checked out successfully!', 'success')
    return redirect(url_for('trainee_dashboard'))


@app.route('/attendance')
def attendance_details():
    tid = session.get('trainee_id')
    if not tid:
        return redirect(url_for('index'))
    trainee = Trainee.query.filter_by(trainee_id=tid).first()
    records = AttendanceRecord.query.filter_by(trainee_id=tid)\
        .order_by(AttendanceRecord.check_in.desc()).all()
    return render_template('attendance_details.html', trainee=trainee, records=records)


# ── Admin routes ──────────────────────────────────────────────────────────────

@app.route('/admin', methods=['GET', 'POST'])
def admin_login():
    if session.get('admin_logged_in'):
        return redirect(url_for('admin_dashboard'))
    if request.method == 'POST':
        if request.form.get('username') == ADMIN_USERNAME and \
           request.form.get('password') == ADMIN_PASSWORD:
            session['admin_logged_in'] = True
            return redirect(url_for('admin_dashboard'))
        flash('Invalid credentials.', 'error')
    return render_template('admin_login.html')


@app.route('/admin/logout')
def admin_logout():
    session.pop('admin_logged_in', None)
    return redirect(url_for('admin_login'))


@app.route('/admin/dashboard')
@admin_required
def admin_dashboard():
    min_h  = get_num('min_hours', 160)
    min_d  = get_num('min_days', 20)
    all_t  = Trainee.query.all()
    active = [t for t in all_t if t.status == 'Active']
    wdrawn = [t for t in all_t if t.status == 'Withdrawn']
    cur_in = AttendanceRecord.query.filter_by(check_out=None).count()
    tot_h  = sum(t.total_hours() for t in all_t)
    compl  = [t for t in active if t.total_hours() >= min_h and t.total_days() >= min_d]
    below  = [t for t in active if t.total_hours() < min_h or t.total_days() < min_d]
    top10  = sorted(active, key=lambda t: t.total_hours(), reverse=True)[:10]
    labs   = get_labs()
    lab_stats = {
        lab: {
            'count': len([t for t in all_t if t.laboratory == lab]),
            'hours': sum(t.total_hours() for t in all_t if t.laboratory == lab)
        } for lab in labs
    }
    trend = []
    for i in range(13, -1, -1):
        day = date.today() - timedelta(days=i)
        recs = AttendanceRecord.query.filter(
            AttendanceRecord.check_in >= datetime.combine(day, datetime.min.time()),
            AttendanceRecord.check_in <  datetime.combine(day + timedelta(1), datetime.min.time()),
            AttendanceRecord.total_hours.isnot(None)
        ).all()
        trend.append({'date': day.strftime('%b %d'), 'hours': round(sum(r.total_hours for r in recs), 2)})

    hm = f"{int(tot_h):02d}:{int((tot_h % 1) * 60):02d}"
    return render_template('admin_dashboard.html',
        total_trainees=len(all_t), active_trainees=len(active),
        withdrawn_trainees=len(wdrawn), currently_in=cur_in,
        total_hours=hm, completed_count=len(compl),
        below_min_count=len(below), top_trainees=top10,
        lab_stats=lab_stats, trend_data=trend, labs=labs)


@app.route('/admin/trainees')
@admin_required
def admin_trainees():
    trainees = Trainee.query.order_by(Trainee.trainee_name).all()
    labs     = get_labs()
    return render_template('admin_trainees.html', trainees=trainees, labs=labs)


@app.route('/admin/trainees/add', methods=['POST'])
@admin_required
def add_trainee():
    tid        = request.form.get('trainee_id', '').strip()
    name       = request.form.get('trainee_name', '').strip()
    lab        = request.form.get('laboratory', '').strip()
    supervisor = request.form.get('supervisor', '').strip()
    status     = request.form.get('status', 'Active')
    if not all([tid, name, lab, supervisor]):
        flash('All fields are required.', 'error')
        return redirect(url_for('admin_trainees'))
    if Trainee.query.filter_by(trainee_id=tid).first():
        flash('Trainee ID already exists.', 'error')
        return redirect(url_for('admin_trainees'))
    db.session.add(Trainee(trainee_id=tid, trainee_name=name,
                           laboratory=lab, supervisor=supervisor, status=status))
    db.session.commit()
    flash(f'Trainee {name} added successfully.', 'success')
    return redirect(url_for('admin_trainees'))


@app.route('/admin/trainees/edit/<int:tid>', methods=['POST'])
@admin_required
def edit_trainee(tid):
    t = Trainee.query.get_or_404(tid)
    t.trainee_name = request.form.get('trainee_name', t.trainee_name).strip()
    t.laboratory   = request.form.get('laboratory', t.laboratory).strip()
    t.supervisor   = request.form.get('supervisor', t.supervisor).strip()
    t.status       = request.form.get('status', t.status)
    db.session.commit()
    flash('Trainee updated successfully.', 'success')
    return redirect(url_for('admin_trainees'))


@app.route('/admin/trainees/delete/<int:tid>', methods=['POST'])
@admin_required
def delete_trainee(tid):
    t = Trainee.query.get_or_404(tid)
    AttendanceRecord.query.filter_by(trainee_id=t.trainee_id).delete()
    db.session.delete(t)
    db.session.commit()
    flash('Trainee deleted.', 'success')
    return redirect(url_for('admin_trainees'))


@app.route('/admin/attendance')
@admin_required
def admin_attendance():
    min_h = get_num('min_hours', 160)
    min_d = get_num('min_days', 20)
    trainees = Trainee.query.order_by(Trainee.trainee_name).all()
    return render_template('admin_attendance.html',
        trainees=trainees, min_hours=min_h, min_days=min_d)



@app.route('/admin/trainee/<int:tid>/attendance')
@admin_required
def admin_trainee_attendance_details(tid):
    trainee = Trainee.query.get_or_404(tid)
    records = AttendanceRecord.query.filter_by(trainee_id=trainee.trainee_id)\
        .order_by(AttendanceRecord.check_in.desc()).all()
    return render_template('attendance_details.html', trainee=trainee, records=records)

@app.route('/admin/settings', methods=['GET', 'POST'])
@admin_required
def admin_settings():
    if request.method == 'POST':
        for field in ['min_hours','min_days','system_name','theme_mode','theme_accent',
                      'status_active','status_withdrawn','status_completed','status_below']:
            val = request.form.get(field, '').strip()
            if val:
                set_setting(field, val)
        # Laboratories
        labs_raw = request.form.get('laboratories_text', '').strip()
        if labs_raw:
            labs_list = [l.strip() for l in labs_raw.splitlines() if l.strip()]
            if labs_list:
                set_setting('laboratories', json.dumps(labs_list))
        db.session.commit()
        flash('Settings saved successfully.', 'success')
        return redirect(url_for('admin_settings'))

    labs = get_labs()
    return render_template('admin_settings.html',
        min_hours          = get_setting('min_hours', '160'),
        min_days           = get_setting('min_days', '20'),
        system_name        = get_setting('system_name', 'Laboratory Training Attendance System'),
        theme_mode         = get_setting('theme_mode', 'dark'),
        theme_accent       = get_setting('theme_accent', '#17c3b2'),
        status_active      = get_setting('status_active', 'Active'),
        status_withdrawn   = get_setting('status_withdrawn', 'Withdrawn'),
        status_completed   = get_setting('status_completed', 'Completed Minimum'),
        status_below       = get_setting('status_below', 'Below Minimum'),
        labs               = labs,
        labs_text          = '\n'.join(labs))


# ── Export ────────────────────────────────────────────────────────────────────

@app.route('/admin/export/attendance')
@admin_required
def export_attendance():
    records = AttendanceRecord.query.order_by(AttendanceRecord.check_in.desc()).all()
    out = io.StringIO()
    w = csv.writer(out)
    w.writerow(['Trainee ID','Trainee Name','Laboratory','Supervisor',
                'Date','Check-In','Check-Out','Total Hours (HH:MM)','Task Summary','Status'])
    for r in records:
        t = Trainee.query.filter_by(trainee_id=r.trainee_id).first()
        w.writerow([r.trainee_id, t.trainee_name if t else '', t.laboratory if t else '',
                    t.supervisor if t else '', r.check_in.strftime('%Y-%m-%d'),
                    r.check_in.strftime('%H:%M'),
                    r.check_out.strftime('%H:%M') if r.check_out else '',
                    r.daily_hours_display(), r.daily_task_summary or '', r.status()])
    resp = make_response(out.getvalue())
    resp.headers['Content-Disposition'] = 'attachment; filename=attendance_records.csv'
    resp.headers['Content-Type'] = 'text/csv; charset=utf-8'
    return resp


@app.route('/admin/export/trainees')
@admin_required
def export_trainees():
    min_h = get_num('min_hours', 160)
    min_d = get_num('min_days', 20)
    trainees = Trainee.query.order_by(Trainee.trainee_name).all()
    out = io.StringIO()
    w = csv.writer(out)
    w.writerow(['Trainee ID','Name','Laboratory','Supervisor',
                'Start Date','Last Attendance','Total Hours','Total Days','Status','Completion'])
    for t in trainees:
        w.writerow([t.trainee_id, t.trainee_name, t.laboratory, t.supervisor,
                    t.start_date() or '', t.last_attendance() or '',
                    t.hours_display(), t.total_days(), t.status, t.status_label(min_h, min_d)])
    resp = make_response(out.getvalue())
    resp.headers['Content-Disposition'] = 'attachment; filename=trainees_list.csv'
    resp.headers['Content-Type'] = 'text/csv; charset=utf-8'
    return resp


if __name__ == '__main__':
    with app.app_context():
        db.create_all()
        init_settings()
    app.run(debug=True)
