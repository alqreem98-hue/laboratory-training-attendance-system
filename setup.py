#!/usr/bin/env python3
"""
Initialize the database and add sample data.
Run once: python setup.py
"""
import random
from datetime import datetime, timedelta
from app import app, db, init_settings, Trainee, AttendanceRecord

with app.app_context():
    db.create_all()
    init_settings()
    print("✅ Database tables created.")
    print("✅ Default settings initialized.")

    if Trainee.query.count() == 0:
        print("\nAdding sample trainees...")
        data = [
            ('T2024001', 'Ahmed Al-Rashidi',  'Characterization Lab',      'Dr. Sara Hassan'),
            ('T2024002', 'Fatima Al-Zahra',   'Analytic Chemistry Lab',    'Dr. Khalid Nasser'),
            ('T2024003', 'Mohammed Al-Otaibi','Microbiology Lab',          'Dr. Layla Mahmoud'),
            ('T2024004', 'Nora Al-Ghamdi',    'Characterization Lab',      'Dr. Sara Hassan'),
            ('T2024005', 'Omar Al-Harbi',     'Analytic Chemistry Lab',    'Dr. Khalid Nasser'),
            ('T2024006', 'Reem Al-Shammari',  'Microbiology Lab',          'Dr. Layla Mahmoud'),
        ]
        tasks = [
            'Sample preparation and characterization testing',
            'Reagent preparation and instrument calibration',
            'Microscopy imaging and documentation',
            'Data analysis and report writing',
            'Equipment maintenance and safety checks',
            'Literature review and experimental planning',
        ]
        for tid, name, lab, sup in data:
            t = Trainee(trainee_id=tid, trainee_name=name, laboratory=lab, supervisor=sup)
            db.session.add(t)
            db.session.flush()
            days = random.randint(8, 20)
            for d in range(days):
                ci = datetime.now() - timedelta(days=d+1)
                ci = ci.replace(hour=8, minute=random.randint(0,30), second=0, microsecond=0)
                co = ci + timedelta(hours=random.randint(6, 9))
                hrs = (co - ci).total_seconds() / 3600
                db.session.add(AttendanceRecord(
                    trainee_id=tid, check_in=ci, check_out=co,
                    total_hours=round(hrs, 4),
                    daily_task_summary=random.choice(tasks)
                ))
        db.session.commit()
        print("✅ Sample data added.")
    else:
        print("ℹ  Data already exists — skipping sample data.")

    print("\n──────────────────────────────────────")
    print("  Ready!  Run:  python app.py")
    print("  Trainee login ID:  T2024001")
    print("  Admin URL:         http://localhost:5000/admin")
    print("  Admin credentials: admin / labadmin2024")
    print("──────────────────────────────────────")
