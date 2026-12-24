import calendar
import mimetypes
import os
from datetime import datetime, date, timedelta
from decimal import Decimal, InvalidOperation
from flask import Flask, Response, current_app, render_template, redirect, url_for, flash, request, abort, send_file
from io import BytesIO
from flask_sqlalchemy import SQLAlchemy
from flask_login import LoginManager, UserMixin, login_user, logout_user, login_required, current_user
from flask_wtf.csrf import CSRFProtect
from werkzeug.security import generate_password_hash, check_password_hash
from sqlalchemy import func
from itsdangerous import BadData, URLSafeSerializer

from .invitation_content import INVITATION, PALETTE

mimetypes.add_type('font/woff2', '.woff2')

db = SQLAlchemy()
login_manager = LoginManager()
csrf = CSRFProtect()

class User(UserMixin, db.Model):
    id = db.Column(db.Integer, primary_key=True)
    email = db.Column(db.String(160), unique=True, nullable=False)
    name = db.Column(db.String(100), nullable=False)
    password_hash = db.Column(db.String(255), nullable=False)
    role = db.Column(db.String(20), nullable=False, default='editor')
    active = db.Column(db.Boolean, default=True, nullable=False)
    def set_password(self, password): self.password_hash = generate_password_hash(password)
    def check_password(self, password): return check_password_hash(self.password_hash, password)
    @property
    def is_active(self): return self.active

class SeatingTable(db.Model):
    id = db.Column(db.Integer, primary_key=True)
    name = db.Column(db.String(100), nullable=False)
    capacity = db.Column(db.Integer, nullable=False, default=8)
    position = db.Column(db.Integer, nullable=False, default=0)


class Guest(db.Model):
    id = db.Column(db.Integer, primary_key=True)
    name = db.Column(db.String(140), nullable=False)
    side = db.Column(db.String(30), default='Общие')
    rsvp = db.Column(db.String(30), default='Ожидает')
    phone = db.Column(db.String(40), default='')
    notes = db.Column(db.Text, default='')
    housing_status = db.Column(db.String(30), nullable=False, default='Уточняется')
    housing_people = db.Column(db.Integer, nullable=False, default=1)
    arrival_date = db.Column(db.Date, nullable=True)
    departure_date = db.Column(db.Date, nullable=True)
    housing_notes = db.Column(db.Text, default='')
    created_at = db.Column(db.DateTime, default=datetime.utcnow)
    table_id = db.Column(db.Integer, db.ForeignKey('seating_table.id'), nullable=True)
    seat_number = db.Column(db.Integer, nullable=True)

class Task(db.Model):
    id = db.Column(db.Integer, primary_key=True)
    title = db.Column(db.String(180), nullable=False)
    due_date = db.Column(db.Date, nullable=True)
    status = db.Column(db.String(30), default='Новая')
    assignee = db.Column(db.String(100), default='')
    priority = db.Column(db.String(20), default='Обычный')
    notes = db.Column(db.Text, default='')

class Vendor(db.Model):
    id = db.Column(db.Integer, primary_key=True)
    category = db.Column(db.String(80), nullable=False)
    name = db.Column(db.String(140), nullable=False)
    contact = db.Column(db.String(140), default='')
    phone = db.Column(db.String(50), default='')
    price = db.Column(db.Numeric(12,2), default=0)
    status = db.Column(db.String(30), default='На рассмотрении')
    notes = db.Column(db.Text, default='')

class BudgetItem(db.Model):
    id = db.Column(db.Integer, primary_key=True)
    category = db.Column(db.String(80), nullable=False)
    title = db.Column(db.String(160), nullable=False)
    planned = db.Column(db.Numeric(12,2), default=0)
    actual = db.Column(db.Numeric(12,2), default=0)
    paid = db.Column(db.Boolean, default=False)
    notes = db.Column(db.Text, default='')
    responsibility = db.Column(db.String(40), nullable=False, default='Молодые')
    vendor_id = db.Column(db.Integer, db.ForeignKey('vendor.id'), nullable=True)
    paid_amount = db.Column(db.Numeric(12, 2), nullable=False, default=0)
    vendor = db.relationship('Vendor')

class TimelineEvent(db.Model):
    id = db.Column(db.Integer, primary_key=True)
    title = db.Column(db.String(180), nullable=False)
    start_time = db.Column(db.String(5), nullable=False)
    duration_minutes = db.Column(db.Integer, nullable=False, default=60)
    location = db.Column(db.String(180), default='')
    responsible = db.Column(db.String(120), default='')
    description = db.Column(db.Text, default='')
    status = db.Column(db.String(30), nullable=False, default='Запланировано')

    @property
    def end_time(self):
        start = datetime.strptime(self.start_time, '%H:%M')
        return (start + timedelta(minutes=self.duration_minutes)).strftime('%H:%M')

@login_manager.user_loader
def load_user(user_id): return db.session.get(User, int(user_id))

def admin_required():
    if not current_user.is_authenticated or current_user.role != 'admin': abort(403)

def editor_required():
    if not current_user.is_authenticated or current_user.role == 'viewer': abort(403)

RU_MONTHS_GENITIVE = (
    'января', 'февраля', 'марта', 'апреля', 'мая', 'июня',
    'июля', 'августа', 'сентября', 'октября', 'ноября', 'декабря',
)
RU_MONTHS_NOMINATIVE = (
    'Январь', 'Февраль', 'Март', 'Апрель', 'Май', 'Июнь',
    'Июль', 'Август', 'Сентябрь', 'Октябрь', 'Ноябрь', 'Декабрь',
)
RU_WEEKDAYS = ('Пн', 'Вт', 'Ср', 'Чт', 'Пт', 'Сб', 'Вс')


def _invitation_serializer():
    return URLSafeSerializer(
        current_app.config['SECRET_KEY'],
        salt='weddingos.guest-invitation',
    )


def guest_invitation_token(guest_id):
    return _invitation_serializer().dumps({'guest_id': guest_id})


def _guest_from_invitation(token):
    try:
        payload = _invitation_serializer().loads(token)
    except BadData:
        return None
    if not isinstance(payload, dict):
        return None
    guest_id = payload.get('guest_id')
    if not isinstance(guest_id, int) or isinstance(guest_id, bool):
        return None
    return db.session.get(Guest, guest_id)


def _wedding_event_date():
    try:
        return date.fromisoformat(os.getenv('WEDDING_DATE', '2027-09-03'))
    except ValueError:
        return date(2027, 9, 3)


def _clock_from_setting(value, fallback):
    try:
        return datetime.strptime(str(value).strip(), '%H:%M').time()
    except (TypeError, ValueError):
        return datetime.strptime(fallback, '%H:%M').time()


def _ics_escape(value):
    return (
        str(value or '')
        .replace('\\', '\\\\')
        .replace(';', '\\;')
        .replace(',', '\\,')
        .replace('\r\n', '\\n')
        .replace('\n', '\\n')
        .replace('\r', '\\n')
    )


def _active_rsvp_criterion():
    return func.coalesce(Guest.rsvp, 'Ожидает') != 'Отказался'


def create_app():
    app = Flask(__name__)
    app.config.update(
        SECRET_KEY=os.environ['SECRET_KEY'],
        SQLALCHEMY_DATABASE_URI='sqlite:////data/weddingos.db',
        SQLALCHEMY_TRACK_MODIFICATIONS=False,
        SESSION_COOKIE_HTTPONLY=True,
        SESSION_COOKIE_SAMESITE='Lax',
        SESSION_COOKIE_SECURE=os.getenv('COOKIE_SECURE', 'true').lower() == 'true',
        REMEMBER_COOKIE_HTTPONLY=True,
        REMEMBER_COOKIE_SECURE=os.getenv('COOKIE_SECURE', 'true').lower() == 'true',
        MAX_CONTENT_LENGTH=2 * 1024 * 1024,
    )
    db.init_app(app); login_manager.init_app(app); login_manager.login_view='login'; csrf.init_app(app)

    @app.after_request
    def headers(response):
        response.headers['X-Content-Type-Options'] = 'nosniff'
        response.headers['X-Frame-Options'] = 'DENY'
        response.headers['Referrer-Policy'] = 'strict-origin-when-cross-origin'
        response.headers['Permissions-Policy'] = 'camera=(), microphone=(), geolocation=()'
        response.headers['Content-Security-Policy'] = "default-src 'self' https://cdn.jsdelivr.net; style-src 'self' 'unsafe-inline' https://cdn.jsdelivr.net; script-src 'self' https://cdn.jsdelivr.net; img-src 'self' data:; object-src 'none'; base-uri 'self'; frame-ancestors 'none'"
        if request.path.startswith('/static/invitation-polish/fonts/'):
            response.headers['Cache-Control'] = 'public, max-age=1209600, immutable'
        elif request.path == '/static/invitation-polish/og-invitation.jpg':
            response.headers['Cache-Control'] = 'public, max-age=86400'
        elif request.path in ('/static/invitation-polish/favicon.svg', '/static/invitation-polish/apple-touch-icon.png'):
            response.headers['Cache-Control'] = 'public, max-age=604800'
        return response

    @app.context_processor
    def inject_globals(): return {'wedding_date': os.getenv('WEDDING_DATE', '2027-09-03'), 'can_edit': current_user.is_authenticated and current_user.role != 'viewer'}

    @app.get('/health')
    def health(): return {'status':'ok'}

    @app.route('/login', methods=['GET','POST'])
    def login():
        if current_user.is_authenticated: return redirect(url_for('dashboard'))
        if request.method == 'POST':
            email=request.form.get('email','').strip().lower(); password=request.form.get('password','')
            user=User.query.filter_by(email=email, active=True).first()
            if user and user.check_password(password):
                login_user(user, remember=False); return redirect(url_for('dashboard'))
            flash('Неверный email или пароль','danger')
        return render_template('login.html')

    @app.post('/logout')
    @login_required
    def logout(): logout_user(); return redirect(url_for('login'))

    @app.get('/')
    @login_required
    def dashboard():
        total= db.session.query(func.coalesce(func.sum(BudgetItem.planned),0)).scalar()
        actual=db.session.query(func.coalesce(func.sum(BudgetItem.actual),0)).scalar()
        return render_template('dashboard.html', guests=Guest.query.count(), tasks=Task.query.filter(Task.status!='Готово').count(), vendors=Vendor.query.count(), planned=total, actual=actual, upcoming=Task.query.filter(Task.status!='Готово').order_by(Task.due_date.asc()).limit(6).all())

    @app.route('/guests', methods=['GET','POST'])
    @login_required
    def guests():
        if request.method == 'POST':
            editor_required()

            name = request.form.get('name', '').strip()
            try:
                people = int(request.form.get('housing_people', '1'))
                arrival = date.fromisoformat(request.form['arrival_date']) if request.form.get('arrival_date') else None
                departure = date.fromisoformat(request.form['departure_date']) if request.form.get('departure_date') else None
            except (ValueError, TypeError):
                flash('Проверьте количество человек и даты.', 'danger')
                return redirect(url_for('guests'))

            if not name or people < 1:
                flash('Укажите имя гостя и корректное количество человек.', 'danger')
                return redirect(url_for('guests'))

            if arrival and departure and departure <= arrival:
                flash('Дата выезда должна быть позже даты заезда.', 'danger')
                return redirect(url_for('guests'))

            status = request.form.get('housing_status', 'Уточняется')
            if status not in ['Нужно', 'Не нужно', 'Уточняется']:
                status = 'Уточняется'
            rsvp = request.form.get('rsvp', 'Ожидает')
            if rsvp not in ['Ожидает', 'Подтвердил', 'Отказался']:
                rsvp = 'Ожидает'

            db.session.add(Guest(
                name=name,
                side=request.form.get('side', '').strip(),
                rsvp=rsvp,
                phone=request.form.get('phone', '').strip(),
                notes=request.form.get('notes', '').strip(),
                housing_status=status,
                housing_people=people,
                arrival_date=arrival,
                departure_date=departure,
                housing_notes=request.form.get('housing_notes', '').strip()
            ))
            db.session.commit()
            flash('Гость добавлен.', 'success')
            return redirect(url_for('guests'))

        items = Guest.query.order_by(Guest.name).all()
        active_rsvp = _active_rsvp_criterion()
        housing_needed_people = db.session.query(
            func.coalesce(func.sum(Guest.housing_people), 0)
        ).filter(Guest.housing_status == 'Нужно', active_rsvp).scalar()

        housing_pending_count = Guest.query.filter(
            Guest.housing_status == 'Уточняется', active_rsvp
        ).count()
        housing_no_count = Guest.query.filter(
            Guest.housing_status == 'Не нужно', active_rsvp
        ).count()
        invite_urls = {
            guest.id: url_for('invitation', token=guest_invitation_token(guest.id))
            for guest in items
        }

        return render_template(
            'guests.html',
            items=items,
            housing_needed_people=housing_needed_people,
            housing_pending_count=housing_pending_count,
            housing_no_count=housing_no_count,
            invite_urls=invite_urls,
        )

    @app.route('/guests/<int:guest_id>/edit', methods=['GET', 'POST'])
    @login_required
    def edit_guest(guest_id):
        editor_required()
        guest = db.get_or_404(Guest, guest_id)

        if request.method == 'POST':
            was_declined = guest.rsvp == 'Отказался'
            name = request.form.get('name', '').strip()

            try:
                people = int(request.form.get('housing_people', '1'))
                arrival = date.fromisoformat(request.form['arrival_date']) if request.form.get('arrival_date') else None
                departure = date.fromisoformat(request.form['departure_date']) if request.form.get('departure_date') else None
            except (ValueError, TypeError):
                flash('Проверьте количество человек и даты.', 'danger')
                return redirect(url_for('edit_guest', guest_id=guest.id))

            if not name or people < 1:
                flash('Укажите имя гостя и корректное количество человек.', 'danger')
                return redirect(url_for('edit_guest', guest_id=guest.id))

            if arrival and departure and departure <= arrival:
                flash('Дата выезда должна быть позже даты заезда.', 'danger')
                return redirect(url_for('edit_guest', guest_id=guest.id))

            status = request.form.get('housing_status', 'Уточняется')
            if status not in ['Нужно', 'Не нужно', 'Уточняется']:
                status = 'Уточняется'
            rsvp = request.form.get('rsvp', 'Ожидает')
            if rsvp not in ['Ожидает', 'Подтвердил', 'Отказался']:
                rsvp = 'Ожидает'

            guest.name = name
            guest.side = request.form.get('side', '').strip()
            guest.rsvp = rsvp
            if rsvp == 'Отказался' or was_declined:
                guest.table_id = None
                guest.seat_number = None
            guest.phone = request.form.get('phone', '').strip()
            guest.notes = request.form.get('notes', '').strip()
            guest.housing_status = status
            guest.housing_people = people
            guest.arrival_date = arrival
            guest.departure_date = departure
            guest.housing_notes = request.form.get('housing_notes', '').strip()

            db.session.commit()
            if rsvp == 'Отказался':
                flash('Изменения сохранены. Гость отмечен как отказавшийся: место в рассадке освобождено, проживание не учитывается.', 'success')
            elif was_declined:
                flash('Изменения сохранены. Гость снова в активном списке; при необходимости назначьте его за стол.', 'success')
            else:
                flash('Изменения сохранены.', 'success')
            return redirect(url_for('guests'))

        return render_template('guest_edit.html', guest=guest)

    @app.route('/guests/export')
    @login_required
    def export_guests():
        from openpyxl import Workbook
        from openpyxl.styles import Font, PatternFill, Alignment
        from openpyxl.utils import get_column_letter

        guests = Guest.query.order_by(Guest.name).all()

        wb = Workbook()
        ws = wb.active
        ws.title = 'Гости'

        headers = [
            'Имя и фамилия',
            'Кем приходится',
            'Телефон',
            'RSVP',
            'Проживание',
            'Количество человек',
            'Дата заезда',
            'Дата выезда',
            'Примечания по проживанию',
            'Общие заметки'
        ]
        ws.append(headers)

        for guest in guests:
            ws.append([
                guest.name or '',
                guest.side or '',
                guest.phone or '',
                guest.rsvp or 'Ожидает',
                guest.housing_status or 'Уточняется',
                guest.housing_people or 1,
                guest.arrival_date,
                guest.departure_date,
                guest.housing_notes or '',
                guest.notes or ''
            ])

        # Оформление заголовка
        for cell in ws[1]:
            cell.font = Font(bold=True, color='FFFFFF')
            cell.fill = PatternFill(
                fill_type='solid',
                fgColor='34495E'
            )
            cell.alignment = Alignment(
                horizontal='center',
                vertical='center',
                wrap_text=True
            )

        # Форматирование данных
        for row in ws.iter_rows(min_row=2):
            for cell in row:
                cell.alignment = Alignment(
                    vertical='top',
                    wrap_text=True
                )
                if isinstance(cell.value, str):
                    cell.data_type = 's'

            for index in (7, 8):
                ws.cell(row=row[0].row, column=index).number_format = 'DD.MM.YYYY'

        widths = [25, 25, 20, 18, 18, 20, 16, 16, 40, 40]
        for index, width in enumerate(widths, start=1):
            ws.column_dimensions[get_column_letter(index)].width = width

        ws.row_dimensions[1].height = 32
        ws.freeze_panes = 'A2'
        ws.auto_filter.ref = ws.dimensions

        output = BytesIO()
        wb.save(output)
        output.seek(0)

        filename = f"WeddingOS_guests_{date.today().isoformat()}.xlsx"

        return send_file(
            output,
            as_attachment=True,
            download_name=filename,
            mimetype='application/vnd.openxmlformats-officedocument.spreadsheetml.sheet'
        )

    @app.get('/invitation')
    @app.get('/invitation/<token>')
    def invitation(token=None):
        guest = None
        if token is not None:
            guest = _guest_from_invitation(token)
            if guest is None:
                abort(404)

        event_date = _wedding_event_date()
        first_weekday, days_in_month = calendar.monthrange(event_date.year, event_date.month)
        calendar_days = [
            {'day': None, 'is_wedding': False}
            for _ in range(first_weekday)
        ] + [
            {'day': day, 'is_wedding': day == event_date.day}
            for day in range(1, days_in_month + 1)
        ]

        events = TimelineEvent.query.order_by(
            TimelineEvent.start_time, TimelineEvent.id
        ).all()
        program = []
        for event in events:
            try:
                end_time = event.end_time
            except (TypeError, ValueError):
                end_time = ''
            program.append({
                'start_time': event.start_time,
                'end_time': end_time,
                'duration_minutes': event.duration_minutes,
                'title': event.title,
                'location': event.location or '',
                'responsible': event.responsible or '',
                'description': event.description or '',
            })
        if not program:
            program = INVITATION['fallback_program']

        phone_href = ''.join(
            char for char in INVITATION['contact_phone']
            if char.isdigit() or char == '+'
        )
        coordinators = []
        for index in (1, 2):
            name = os.getenv(f'WEDDING_COORDINATOR_{index}_NAME', '').strip()
            phone = os.getenv(f'WEDDING_COORDINATOR_{index}_PHONE', '').strip()
            if name or phone:
                coordinators.append({
                    'name': name or f'Координатор {index}',
                    'phone': phone,
                    'phone_href': ''.join(
                        char for char in phone if char.isdigit() or char == '+'
                    ),
                })
        transfer_info = os.getenv(
            'WEDDING_TRANSFER_INFO',
            'Для большинства гостей будет организован трансфер. '
            'Время и место сбора сообщим дополнительно.',
        ).strip()
        public_base_url = os.getenv('WEDDING_PUBLIC_URL', '').strip().rstrip('/')
        og_image_path = url_for('static', filename='invitation-polish/og-invitation.jpg')
        if public_base_url:
            public_invitation_url = public_base_url + request.path
            if request.query_string:
                public_invitation_url += '?' + request.query_string.decode('utf-8', 'ignore')
            public_og_image_url = public_base_url + og_image_path
        else:
            public_invitation_url = request.url
            public_og_image_url = url_for(
                'static', filename='invitation-polish/og-invitation.jpg', _external=True
            )
        return render_template(
            'invitation.html',
            guest=guest,
            token=token,
            program=program,
            palette=PALETTE,
            calendar_days=calendar_days,
            weekdays=RU_WEEKDAYS,
            month_title=RU_MONTHS_NOMINATIVE[event_date.month - 1],
            month_genitive=RU_MONTHS_GENITIVE[event_date.month - 1],
            wedding_day=event_date.day,
            wedding_date_iso=event_date.isoformat(),
            wedding_date_long=f'{event_date.day} {RU_MONTHS_GENITIVE[event_date.month - 1]} {event_date.year} г.',
            calendar_year=event_date.year,
            phone_href=phone_href,
            coordinators=coordinators,
            transfer_info=transfer_info,
            public_invitation_url=public_invitation_url,
            public_og_image_url=public_og_image_url,
            **INVITATION,
        )

    @app.post('/invitation/<token>/rsvp')
    def invitation_rsvp(token):
        guest = _guest_from_invitation(token)
        if guest is None:
            abort(404)

        response = request.form.get('response', '').strip()
        if response not in ('Подтвердил', 'Отказался'):
            flash('Выберите, пожалуйста, один из вариантов ответа.', 'danger')
            return redirect(url_for('invitation', token=token) + '#rsvp')

        was_declined = guest.rsvp == 'Отказался'
        guest.rsvp = response
        if response == 'Отказался' or was_declined:
            guest.table_id = None
            guest.seat_number = None
        db.session.commit()
        if response == 'Подтвердил':
            flash('Спасибо! Мы очень рады, что вы будете с нами.', 'success')
        else:
            flash('Спасибо, что ответили. Нам будет вас не хватать.', 'info')
        return redirect(url_for('invitation', token=token) + '#rsvp')

    @app.get('/invitation/calendar.ics')
    def invitation_calendar():
        event_date = _wedding_event_date()
        start_time = _clock_from_setting(INVITATION['wedding_time'], '15:00')
        end_time = _clock_from_setting(INVITATION['wedding_end_time'], '23:00')
        start_at = datetime.combine(event_date, start_time)
        end_at = datetime.combine(event_date, end_time)
        if end_at <= start_at:
            end_at += timedelta(days=1)

        summary = f"Свадьба: {INVITATION['partner_one']} и {INVITATION['partner_two']}"
        location = ', '.join(
            part for part in (INVITATION['venue_name'], INVITATION['venue_address']) if part
        )
        ics_lines = [
            'BEGIN:VCALENDAR',
            'VERSION:2.0',
            'PRODID:-//WeddingOS//Wedding Invitation//RU',
            'CALSCALE:GREGORIAN',
            'METHOD:PUBLISH',
            'BEGIN:VEVENT',
            f"UID:wedding-{event_date.isoformat()}@weddingos.local",
            f"DTSTAMP:{datetime.utcnow().strftime('%Y%m%dT%H%M%SZ')}",
            f"DTSTART:{start_at.strftime('%Y%m%dT%H%M%S')}",
            f"DTEND:{end_at.strftime('%Y%m%dT%H%M%S')}",
            f"SUMMARY:{_ics_escape(summary)}",
            f"LOCATION:{_ics_escape(location)}",
            f"DESCRIPTION:{_ics_escape(INVITATION['hero_phrase'])}",
            'END:VEVENT',
            'END:VCALENDAR',
            '',
        ]
        return Response(
            '\r\n'.join(ics_lines),
            mimetype='text/calendar',
            headers={
                'Content-Disposition': 'attachment; filename="wedding-invitation.ics"',
            },
        )

    @app.route('/tasks', methods=['GET','POST'])
    @login_required
    def tasks():
        if request.method=='POST':
            editor_required()
            due=request.form.get('due_date') or None
            db.session.add(Task(title=request.form['title'].strip(), due_date=date.fromisoformat(due) if due else None, assignee=request.form.get('assignee','').strip(), priority=request.form.get('priority','Обычный'), notes=request.form.get('notes','').strip())); db.session.commit(); flash('Задача добавлена','success'); return redirect(url_for('tasks'))
        return render_template('list.html', section='Задачи', items=Task.query.order_by(Task.due_date.is_(None),Task.due_date).all(), fields=[('title','Задача'),('due_date','Срок'),('status','Статус'),('assignee','Ответственный'),('priority','Приоритет')], form_fields=[('title','Название задачи','text'),('due_date','Срок','date'),('assignee','Ответственный','text'),('notes','Заметки','text')], statuses=['Новая','В работе','Ожидает','Готово'])

    @app.route('/vendors', methods=['GET','POST'])
    @login_required
    def vendors():
        if request.method == 'POST':
            editor_required()
            try:
                price = Decimal(request.form.get('price') or '0')
            except InvalidOperation:
                flash('Проверьте стоимость подрядчика.', 'danger')
                return redirect(url_for('vendors'))

            category = request.form.get('category', '').strip()
            name = request.form.get('name', '').strip()
            if not category or not name or price < 0:
                flash('Укажите категорию, название и корректную стоимость.', 'danger')
                return redirect(url_for('vendors'))

            status = request.form.get('status', 'На рассмотрении')
            if status not in ['На рассмотрении', 'Связались', 'Договорились', 'Отказ']:
                status = 'На рассмотрении'

            db.session.add(Vendor(
                category=category,
                name=name,
                contact=request.form.get('contact', '').strip(),
                phone=request.form.get('phone', '').strip(),
                price=price,
                status=status,
                notes=request.form.get('notes', '').strip()
            ))
            db.session.commit()
            flash('Подрядчик добавлен.', 'success')
            return redirect(url_for('vendors'))

        return render_template(
            'list.html',
            section='Подрядчики',
            items=Vendor.query.order_by(Vendor.category, Vendor.name).all(),
            fields=[
                ('category', 'Категория'),
                ('name', 'Название'),
                ('contact', 'Контакт'),
                ('phone', 'Телефон'),
                ('price', 'Стоимость'),
                ('status', 'Статус')
            ],
            form_fields=[
                ('category', 'Категория', 'text'),
                ('name', 'Название', 'text'),
                ('contact', 'Контактное лицо', 'text'),
                ('phone', 'Телефон', 'text'),
                ('price', 'Стоимость', 'number'),
                ('notes', 'Заметки', 'text')
            ],
            statuses=['На рассмотрении', 'Связались', 'Договорились', 'Отказ']
        )

    @app.route('/vendors/<int:vendor_id>/edit', methods=['GET','POST'])
    @login_required
    def edit_vendor(vendor_id):
        editor_required()
        item = db.get_or_404(Vendor, vendor_id)

        if request.method == 'POST':
            try:
                price = Decimal(request.form.get('price') or '0')
            except InvalidOperation:
                flash('Проверьте стоимость подрядчика.', 'danger')
                return redirect(url_for('edit_vendor', vendor_id=item.id))

            category = request.form.get('category', '').strip()
            name = request.form.get('name', '').strip()
            if not category or not name or price < 0:
                flash('Укажите категорию, название и корректную стоимость.', 'danger')
                return redirect(url_for('edit_vendor', vendor_id=item.id))

            status = request.form.get('status', 'На рассмотрении')
            if status not in ['На рассмотрении', 'Связались', 'Договорились', 'Отказ']:
                status = 'На рассмотрении'

            item.category = category
            item.name = name
            item.contact = request.form.get('contact', '').strip()
            item.phone = request.form.get('phone', '').strip()
            item.price = price
            item.status = status
            item.notes = request.form.get('notes', '').strip()

            db.session.commit()
            flash('Изменения подрядчика сохранены. Стоимость обновлена в связанных статьях бюджета.', 'success')
            return redirect(url_for('vendors'))

        return render_template('vendor_edit.html', item=item)

    @app.route('/budget', methods=['GET','POST'])
    @login_required
    def budget():
        if request.method == 'POST':
            editor_required()

            try:
                planned = Decimal(request.form.get('planned') or '0')
                actual_raw = request.form.get('actual', '').strip()
                actual = Decimal(actual_raw) if actual_raw else None
                paid_amount = Decimal(request.form.get('paid_amount') or '0')
            except InvalidOperation:
                flash('Проверьте суммы.', 'danger')
                return redirect(url_for('budget'))

            category = request.form.get('category', '').strip()
            title = request.form.get('title', '').strip()
            responsibility = request.form.get('responsibility', 'Молодые')

            if (not category or not title or planned < 0
                    or (actual is not None and actual < 0)
                    or paid_amount < 0):
                flash('Проверьте название, категорию и суммы.', 'danger')
                return redirect(url_for('budget'))

            if responsibility not in ['Родители жениха', 'Родители невесты', 'Молодые']:
                responsibility = 'Молодые'

            db.session.add(BudgetItem(
                category=category,
                title=title,
                planned=planned,
                actual=actual,
                paid_amount=paid_amount,
                notes=request.form.get('notes', '').strip(),
                responsibility=responsibility
            ))
            db.session.commit()
            flash('Статья бюджета добавлена.', 'success')
            return redirect(url_for('budget'))

        items = BudgetItem.query.order_by(
            BudgetItem.category, BudgetItem.title
        ).all()

        planned = sum((x.planned or 0 for x in items), Decimal(0))
        actual = sum(
            (x.actual for x in items if x.actual not in (None, 0)),
            Decimal(0)
        )
        remaining = sum(
            (
                (x.actual if x.actual not in (None, 0) else (x.planned or 0))
                - (x.paid_amount or 0)
                for x in items
            ),
            Decimal(0)
        )

        return render_template(
            'budget.html',
            items=items,
            planned=planned,
            actual=actual,
            remaining=remaining
        )

    @app.route('/budget/<int:item_id>/edit', methods=['GET','POST'])
    @login_required
    def edit_budget(item_id):
        editor_required()
        item = db.get_or_404(BudgetItem, item_id)

        if request.method == 'POST':
            category = request.form.get('category', '').strip()
            title = request.form.get('title', '').strip()

            try:
                planned = Decimal(request.form.get('planned') or '0')
                actual_raw = request.form.get('actual', '').strip()
                actual = Decimal(actual_raw) if actual_raw else None
                paid_amount = Decimal(request.form.get('paid_amount') or '0')
            except InvalidOperation:
                flash('Проверьте суммы.', 'danger')
                return redirect(url_for('edit_budget', item_id=item.id))

            responsibility = request.form.get('responsibility', 'Молодые')

            if (not category or not title or planned < 0
                    or (actual is not None and actual < 0)
                    or paid_amount < 0):
                flash('Проверьте название, категорию и суммы.', 'danger')
                return redirect(url_for('edit_budget', item_id=item.id))

            if responsibility not in ['Родители жениха', 'Родители невесты', 'Молодые']:
                responsibility = 'Молодые'

            item.category = category
            item.title = title
            item.planned = planned
            item.actual = actual
            item.paid_amount = paid_amount
            item.notes = request.form.get('notes', '').strip()
            item.responsibility = responsibility

            db.session.commit()
            flash('Изменения сохранены.', 'success')
            return redirect(url_for('budget'))

        return render_template('budget_edit.html', item=item)

    @app.post('/toggle-task/<int:item_id>')
    @login_required
    def toggle_task(item_id):
        editor_required(); item=db.get_or_404(Task,item_id); item.status='Готово' if item.status!='Готово' else 'В работе'; db.session.commit(); return redirect(url_for('tasks'))

    @app.post('/delete/<kind>/<int:item_id>')
    @login_required
    def delete_item(kind,item_id):
        model={'guest':Guest,'task':Task,'vendor':Vendor,'budget':BudgetItem,'timeline':TimelineEvent}.get(kind)
        if not model: abort(404)
        editor_required()
        item=db.get_or_404(model,item_id)
        if kind == 'vendor':
            BudgetItem.query.filter_by(vendor_id=item.id).update(
                {BudgetItem.vendor_id: None},
                synchronize_session=False
            )
        db.session.delete(item)
        db.session.commit()
        flash('Запись удалена','success')
        return redirect(request.referrer or url_for('dashboard'))

    @app.route('/timeline', methods=['GET', 'POST'])
    @login_required
    def timeline():
        statuses = ['Запланировано', 'Подтверждено', 'Завершено']

        if request.method == 'POST':
            editor_required()
            title = request.form.get('title', '').strip()
            start_time = request.form.get('start_time', '').strip()

            try:
                datetime.strptime(start_time, '%H:%M')
                duration = int(request.form.get('duration_minutes', '60'))
                if duration < 1 or duration > 1440:
                    raise ValueError
            except (ValueError, TypeError):
                flash('Проверьте время начала и длительность события.', 'danger')
                return redirect(url_for('timeline'))

            if not title:
                flash('Укажите название события.', 'danger')
                return redirect(url_for('timeline'))

            db.session.add(TimelineEvent(
                title=title,
                start_time=start_time,
                duration_minutes=duration,
                location=request.form.get('location', '').strip(),
                responsible=request.form.get('responsible', '').strip(),
                description=request.form.get('description', '').strip(),
                status='Запланировано'
            ))
            db.session.commit()
            flash('Событие добавлено.', 'success')
            return redirect(url_for('timeline'))

        events = TimelineEvent.query.order_by(
            TimelineEvent.start_time, TimelineEvent.id
        ).all()
        return render_template('timeline.html', events=events)

    @app.route('/timeline/<int:event_id>/edit', methods=['GET', 'POST'])
    @login_required
    def edit_timeline_event(event_id):
        editor_required()
        event = db.get_or_404(TimelineEvent, event_id)
        statuses = ['Запланировано', 'Подтверждено', 'Завершено']

        if request.method == 'POST':
            title = request.form.get('title', '').strip()
            start_time = request.form.get('start_time', '').strip()

            try:
                datetime.strptime(start_time, '%H:%M')
                duration = int(request.form.get('duration_minutes', '60'))
                if duration < 1 or duration > 1440:
                    raise ValueError
            except (ValueError, TypeError):
                flash('Проверьте время начала и длительность события.', 'danger')
                return redirect(url_for('edit_timeline_event', event_id=event.id))

            if not title:
                flash('Укажите название события.', 'danger')
                return redirect(url_for('edit_timeline_event', event_id=event.id))

            status = request.form.get('status', 'Запланировано')
            if status not in statuses:
                status = 'Запланировано'

            event.title = title
            event.start_time = start_time
            event.duration_minutes = duration
            event.location = request.form.get('location', '').strip()
            event.responsible = request.form.get('responsible', '').strip()
            event.description = request.form.get('description', '').strip()
            event.status = status

            db.session.commit()
            flash('Изменения сохранены.', 'success')
            return redirect(url_for('timeline'))

        return render_template(
            'timeline_edit.html', event=event, statuses=statuses
        )


    @app.post('/seating/table')
    @login_required
    def create_seating_table():
        editor_required()
        name = request.form.get('name', '').strip()
        try:
            capacity = int(request.form.get('capacity', '8'))
        except (ValueError, TypeError):
            capacity = 0
        if not name or not 1 <= capacity <= 50:
            flash('Укажите название стола и вместимость от 1 до 50 человек.', 'danger')
            return redirect(url_for('seating'))
        position = (db.session.query(func.coalesce(func.max(SeatingTable.position), 0)).scalar() or 0) + 1
        db.session.add(SeatingTable(name=name, capacity=capacity, position=position))
        db.session.commit()
        flash('Стол добавлен.', 'success')
        return redirect(url_for('seating'))

    @app.post('/seating/assign/<int:guest_id>')
    @login_required
    def assign_seating(guest_id):
        editor_required()
        guest = db.get_or_404(Guest, guest_id)
        raw_table_id = request.form.get('table_id', '').strip()
        raw_seat = request.form.get('seat_number', '').strip()

        if not raw_table_id:
            guest.table_id = None
            guest.seat_number = None
            db.session.commit()
            flash(f'Гость «{guest.name}» убран из рассадки.', 'success')
            return redirect(url_for('seating'))

        try:
            table = db.session.get(SeatingTable, int(raw_table_id))
            seat_number = int(raw_seat) if raw_seat else None
        except (ValueError, TypeError):
            table = None
            seat_number = None

        if table is None:
            flash('Выберите существующий стол.', 'danger')
            return redirect(url_for('seating'))

        if guest.rsvp == 'Отказался':
            flash(f'Гость «{guest.name}» отметил, что не сможет прийти. Сначала измените его ответ в разделе «Гости».', 'danger')
            return redirect(url_for('seating'))

        active_rsvp = _active_rsvp_criterion()
        occupied_count = Guest.query.filter(
            Guest.table_id == table.id, Guest.id != guest.id, active_rsvp
        ).count()

        if guest.table_id != table.id and occupied_count >= table.capacity:
            flash(f'За столом «{table.name}» нет свободных мест.', 'danger')
            return redirect(url_for('seating'))

        if raw_seat:
            if seat_number is None or seat_number < 1 or seat_number > table.capacity:
                flash(f'Номер места должен быть от 1 до {table.capacity}.', 'danger')
                return redirect(url_for('seating'))

            occupied_seat = Guest.query.filter(
                Guest.table_id == table.id,
                Guest.seat_number == seat_number,
                Guest.id != guest.id,
                active_rsvp,
            ).first()

            if occupied_seat:
                flash(f'Место №{seat_number} за этим столом уже занято.', 'danger')
                return redirect(url_for('seating'))

        guest.table_id = table.id
        guest.seat_number = seat_number
        db.session.commit()
        flash(f'Гость «{guest.name}» назначен за стол «{table.name}».', 'success')
        return redirect(url_for('seating'))

    @app.post('/seating/table/<int:table_id>/delete')
    @login_required
    def delete_seating_table(table_id):
        editor_required()
        table = db.get_or_404(SeatingTable, table_id)
        Guest.query.filter_by(table_id=table.id).update(
            {Guest.table_id: None, Guest.seat_number: None},
            synchronize_session=False
        )
        db.session.delete(table)
        db.session.commit()
        flash('Стол удалён. Гости перенесены в список без места.', 'success')
        return redirect(url_for('seating'))

    @app.get('/seating')
    @login_required
    def seating():
        tables = SeatingTable.query.order_by(SeatingTable.position, SeatingTable.id).all()
        guests = Guest.query.order_by(Guest.name).all()
        active_guests = [guest for guest in guests if guest.rsvp != 'Отказался']
        declined_guests = [guest for guest in guests if guest.rsvp == 'Отказался']
        active_rsvp = _active_rsvp_criterion()
        table_guests = {
            table.id: Guest.query.filter(
                Guest.table_id == table.id, active_rsvp
            ).order_by(
                Guest.seat_number.is_(None), Guest.seat_number, Guest.name
            ).all()
            for table in tables
        }
        unassigned = [guest for guest in active_guests if guest.table_id is None]
        assigned_count = sum(
            1 for guest in active_guests if guest.table_id is not None
        )
        return render_template(
            'seating.html', tables=tables, guests=guests,
            active_guests=active_guests, declined_guests=declined_guests,
            table_guests=table_guests, unassigned=unassigned,
            assigned_count=assigned_count,
        )

    @app.route('/users', methods=['GET','POST'])
    @login_required
    def users():
        admin_required()
        if request.method=='POST':
            email=request.form['email'].strip().lower(); name=request.form['name'].strip(); password=request.form['password']; role=request.form.get('role','editor')
            if User.query.filter_by(email=email).first(): flash('Такой email уже существует','danger')
            elif len(password)<12: flash('Пароль должен содержать минимум 12 символов','danger')
            else:
                u=User(email=email,name=name,role=role); u.set_password(password); db.session.add(u); db.session.commit(); flash('Пользователь создан','success')
            return redirect(url_for('users'))
        return render_template('users.html', users=User.query.order_by(User.id).all())

    with app.app_context():
        os.makedirs('/data', exist_ok=True)
        db.create_all()

        guest_columns = {column['name'] for column in db.inspect(db.engine).get_columns('guest')}
        with db.engine.begin() as connection:
            if 'table_id' not in guest_columns:
                connection.execute(db.text(
                    "ALTER TABLE guest ADD COLUMN table_id INTEGER REFERENCES seating_table(id)"
                ))
            if 'seat_number' not in guest_columns:
                connection.execute(db.text(
                    "ALTER TABLE guest ADD COLUMN seat_number INTEGER"
                ))
        email=os.getenv('ADMIN_EMAIL','').strip().lower(); password=os.getenv('ADMIN_PASSWORD','')
        if email and password and not User.query.filter_by(email=email).first():
            u=User(email=email,name=os.getenv('ADMIN_NAME','Организатор'),role='admin'); u.set_password(password); db.session.add(u); db.session.commit()
    return app
