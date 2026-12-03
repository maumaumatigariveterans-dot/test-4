import os, re, secrets, sqlite3
from datetime import datetime, timezone
from functools import wraps
from werkzeug.security import generate_password_hash, check_password_hash
from flask import Flask, render_template, request, redirect, url_for, session, flash, abort

APP_DIR = os.path.dirname(os.path.abspath(__file__))
DB_PATH = os.environ.get('DATABASE_PATH', os.path.join(APP_DIR, 'veydris_demo.db'))
app = Flask(__name__)
app.secret_key = os.environ.get('SECRET_KEY', 'local-demo-only-change-this-secret')
app.config['MAX_CONTENT_LENGTH'] = 2 * 1024 * 1024

DEMO_NOTICE = 'DEMONSTRATION ONLY — VEYDRIS GLOBAL VENTURES is a fictional demo platform. No real bank account, funds, deposits, transfers or financial services are provided.'

def db():
    con = sqlite3.connect(DB_PATH)
    con.row_factory = sqlite3.Row
    return con

def init_db():
    with db() as con:
        con.executescript('''
        CREATE TABLE IF NOT EXISTS clients (
            id INTEGER PRIMARY KEY AUTOINCREMENT, name TEXT NOT NULL, email TEXT NOT NULL UNIQUE,
            account_no TEXT NOT NULL UNIQUE, password_hash TEXT NOT NULL, access_token TEXT NOT NULL UNIQUE,
            balance_cents INTEGER NOT NULL DEFAULT 0, created_at TEXT NOT NULL
        );
        CREATE TABLE IF NOT EXISTS transactions (
            id INTEGER PRIMARY KEY AUTOINCREMENT, client_id INTEGER NOT NULL,
            kind TEXT NOT NULL, amount_cents INTEGER NOT NULL, description TEXT NOT NULL,
            reference TEXT NOT NULL, created_at TEXT NOT NULL,
            FOREIGN KEY(client_id) REFERENCES clients(id)
        );
        ''')

def now(): return datetime.now(timezone.utc).strftime('%Y-%m-%d %H:%M UTC')
def money(cents): return f'${cents/100:,.2f}'
app.jinja_env.filters['money'] = money

def admin_required(fn):
    @wraps(fn)
    def wrapped(*a, **kw):
        if not session.get('admin'): return redirect(url_for('admin_login'))
        return fn(*a, **kw)
    return wrapped

def client_required(fn):
    @wraps(fn)
    def wrapped(*a, **kw):
        if not session.get('client_id'): return redirect(url_for('home'))
        return fn(*a, **kw)
    return wrapped

@app.context_processor
def inject_notice(): return {'demo_notice': DEMO_NOTICE}

@app.route('/')
def home():
    return render_template('home.html')

@app.route('/admin/login', methods=['GET','POST'])
def admin_login():
    if request.method == 'POST':
        username = os.environ.get('ADMIN_USERNAME', 'admin')
        password = os.environ.get('ADMIN_PASSWORD', 'ChangeMe123!')
        if request.form.get('username','') == username and request.form.get('password','') == password:
            session.clear(); session['admin'] = True
            return redirect(url_for('admin_dashboard'))
        flash('Login details were not recognised.', 'error')
    return render_template('admin_login.html')

@app.route('/admin/logout')
def admin_logout():
    session.clear(); return redirect(url_for('home'))

@app.route('/admin')
@admin_required
def admin_dashboard():
    with db() as con:
        clients = con.execute('SELECT * FROM clients ORDER BY id DESC').fetchall()
        total = con.execute('SELECT COALESCE(SUM(balance_cents),0) n FROM clients').fetchone()['n']
        tx_count = con.execute('SELECT COUNT(*) n FROM transactions').fetchone()['n']
    return render_template('admin.html', clients=clients, total=total, tx_count=tx_count)

@app.route('/admin/create-client', methods=['POST'])
@admin_required
def create_client():
    name = request.form.get('name','').strip()
    email = request.form.get('email','').strip().lower()
    password = request.form.get('password','')
    if not name or not re.match(r'^[^@\s]+@[^@\s]+\.[^@\s]+$', email) or len(password) < 8:
        flash('Enter a name, valid email and password of at least 8 characters.', 'error')
        return redirect(url_for('admin_dashboard'))
    token = secrets.token_urlsafe(28)
    account = 'VG' + ''.join(secrets.choice('0123456789') for _ in range(10))
    try:
        with db() as con:
            con.execute('INSERT INTO clients(name,email,account_no,password_hash,access_token,created_at) VALUES(?,?,?,?,?,?)',
                        (name,email,account,generate_password_hash(password),token,now()))
        flash('Client created. Copy the private client access link from the client list.', 'success')
    except sqlite3.IntegrityError:
        flash('That email is already registered in this demo.', 'error')
    return redirect(url_for('admin_dashboard'))

@app.route('/admin/client/<int:client_id>/adjust', methods=['POST'])
@admin_required
def adjust_balance(client_id):
    kind = request.form.get('kind')
    description = request.form.get('description','Demo adjustment').strip()[:120] or 'Demo adjustment'
    try: amount = round(float(request.form.get('amount','0')) * 100)
    except ValueError: amount = 0
    if kind not in ('credit','debit') or amount <= 0 or amount > 100000000:
        flash('Enter a valid positive amount and choose credit or debit.', 'error')
        return redirect(url_for('admin_dashboard'))
    delta = amount if kind == 'credit' else -amount
    with db() as con:
        client = con.execute('SELECT * FROM clients WHERE id=?',(client_id,)).fetchone()
        if not client: abort(404)
        if client['balance_cents'] + delta < 0:
            flash('A demo debit cannot exceed the available balance.', 'error')
            return redirect(url_for('admin_dashboard'))
        con.execute('UPDATE clients SET balance_cents=balance_cents+? WHERE id=?',(delta,client_id))
        con.execute('INSERT INTO transactions(client_id,kind,amount_cents,description,reference,created_at) VALUES(?,?,?,?,?,?)',
                    (client_id,kind,amount,description,'VG-'+secrets.token_hex(5).upper(),now()))
    flash(f'Demo {kind} recorded.', 'success')
    return redirect(url_for('admin_dashboard'))

@app.route('/client/<token>', methods=['GET','POST'])
def client_access(token):
    with db() as con: client = con.execute('SELECT * FROM clients WHERE access_token=?',(token,)).fetchone()
    if not client: abort(404)
    if request.method == 'POST':
        if request.form.get('email','').strip().lower() == client['email'] and check_password_hash(client['password_hash'], request.form.get('password','')):
            session.clear(); session['client_id'] = client['id']
            return redirect(url_for('client_dashboard', token=token))
        flash('The email or password is incorrect.', 'error')
    if session.get('client_id') == client['id']:
        return redirect(url_for('client_dashboard', token=token))
    return render_template('client_login.html', client=client)

@app.route('/client/<token>/dashboard')
@client_required
def client_dashboard(token):
    with db() as con:
        client = con.execute('SELECT * FROM clients WHERE id=? AND access_token=?',(session['client_id'],token)).fetchone()
        if not client: session.clear(); abort(403)
        tx = con.execute('SELECT * FROM transactions WHERE client_id=? ORDER BY id DESC',(client['id'],)).fetchall()
    return render_template('client.html', client=client, transactions=tx)

@app.route('/client/logout')
def client_logout():
    session.clear(); return redirect(url_for('home'))

@app.errorhandler(404)
def not_found(e): return render_template('error.html', code=404, message='This demo page or client link could not be found.'), 404

init_db()
if __name__ == '__main__':
    app.run(host='0.0.0.0', port=int(os.environ.get('PORT', 5000)), debug=False)
