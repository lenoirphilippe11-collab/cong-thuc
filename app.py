import os
import sqlite3
from flask import Flask, render_template, request, redirect, url_for, session, flash
from werkzeug.utils import secure_filename

app = Flask(__name__)
app.config['SECRET_KEY'] = 'khoa_bi_mat_ung_dung_cong_thuc'
app.config['UPLOAD_FOLDER'] = 'static/uploads'
app.config['DATABASE'] = 'co_so_du_lieu.db'

# Tạo sẵn thư mục uploads nếu chưa tồn tại
os.makedirs(app.config['UPLOAD_FOLDER'], exist_ok=True)

def lay_ket_noi():
    ket_noi = sqlite3.connect(app.config['DATABASE'])
    ket_noi.row_factory = sqlite3.Row
    return ket_noi

def khoi_tao_co_so_du_lieu():
    with lay_ket_noi() as ket_noi:
        ket_noi.execute('''
            CREATE TABLE IF NOT EXISTS nguoi_dung (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                ten_dang_nhap TEXT UNIQUE NOT NULL,
                mat_khau TEXT NOT NULL
            )
        ''')
        ket_noi.execute('''
            CREATE TABLE IF NOT EXISTS cong_thuc (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                ten_mon_an TEXT NOT NULL,
                nguyen_lieu TEXT NOT NULL,
                buoc_thuc_hien TEXT NOT NULL,
                hinh_anh TEXT,
                nguoi_tao TEXT NOT NULL
            )
        ''')
        ket_noi.commit()


@app.route('/')
def trang_chu():
    tu_khoa_tim_kiem = request.args.get('tu_khoa', '')
    with lay_ket_noi() as ket_noi:
        if tu_khoa_tim_kiem:
            danh_sach_cong_thuc = ket_noi.execute(
                'SELECT * FROM cong_thuc WHERE ten_mon_an LIKE ?', 
                ('%' + tu_khoa_tim_kiem + '%',)
            ).fetchall()
        else:
            danh_sach_cong_thuc = ket_noi.execute('SELECT * FROM cong_thuc ORDER BY id DESC').fetchall()
    
    return render_template('index.html', danh_sach_cong_thuc=danh_sach_cong_thuc, tu_khoa_tim_kiem=tu_khoa_tim_kiem)

@app.route('/dang_nhap', methods=['GET', 'POST'])
def dang_nhap():
    if request.method == 'POST':
        hanh_dong = request.form.get('hanh_dong')
        ten_dang_nhap = request.form.get('ten_dang_nhap')
        mat_khau = request.form.get('mat_khau')

        with lay_ket_noi() as ket_noi:
            if hanh_dong == 'dang_ky':
                try:
                    ket_noi.execute('INSERT INTO nguoi_dung (ten_dang_nhap, mat_khau) VALUES (?, ?)', 
                                    (ten_dang_nhap, mat_khau))
                    ket_noi.commit()
                    flash('Dang ky thanh cong! Ban co the dang nhap.', 'thanh_cong')
                except sqlite3.IntegrityError:
                    flash('Ten dang nhap da ton tai!', 'loi')
            elif hanh_dong == 'dang_nhap':
                nguoi_dung = ket_noi.execute(
                    'SELECT * FROM nguoi_dung WHERE ten_dang_nhap = ? AND mat_khau = ?', 
                    (ten_dang_nhap, mat_khau)
                ).fetchone()
                
                if nguoi_dung:
                    session['nguoi_dung_hien_tai'] = ten_dang_nhap
                    flash('Dang nhap thanh cong!', 'thanh_cong')
                    return redirect(url_for('trang_chu'))
                else:
                    flash('Sai ten dang nhap hoac mat khau!', 'loi')
                    
    return render_template('login.html')

@app.route('/dang_xuat')
def dang_xuat():
    session.pop('nguoi_dung_hien_tai', None)
    flash('Ban da dang xuat.', 'thong_tin')
    return redirect(url_for('trang_chu'))

@app.route('/them', methods=['GET', 'POST'])
def them_cong_thuc():
    if 'nguoi_dung_hien_tai' not in session:
        flash('Ban phai dang nhap de them cong thuc!', 'loi')
        return redirect(url_for('dang_nhap'))

    if request.method == 'POST':
        ten_mon_an = request.form.get('ten_mon_an')
        nguyen_lieu = request.form.get('nguyen_lieu')
        buoc_thuc_hien = request.form.get('buoc_thuc_hien')
        nguoi_tao = session['nguoi_dung_hien_tai']
        hinh_anh = 'mac_dinh.jpg' # Anh mac dinh

        file_anh = request.files.get('hinh_anh')
        if file_anh and file_anh.filename != '':
            ten_file_an_hoan_hao = secure_filename(file_anh.filename)
            file_anh.save(os.path.join(app.config['UPLOAD_FOLDER'], ten_file_an_hoan_hao))
            hinh_anh = ten_file_an_hoan_hao

        with lay_ket_noi() as ket_noi:
            ket_noi.execute(
                'INSERT INTO cong_thuc (ten_mon_an, nguyen_lieu, buoc_thuc_hien, hinh_anh, nguoi_tao) VALUES (?, ?, ?, ?, ?)',
                (ten_mon_an, nguyen_lieu, buoc_thuc_hien, hinh_anh, nguoi_tao)
            )
            ket_noi.commit()
        
        flash('Them cong thuc thanh cong!', 'thanh_cong')
        return redirect(url_for('trang_chu'))

    return render_template('form.html', cong_thuc=None, tieu_de='Them Cong Thuc Moi')

@app.route('/sua/<int:id>', methods=['GET', 'POST'])
def sua_cong_thuc(id):
    if 'nguoi_dung_hien_tai' not in session:
        flash('Ban phai dang nhap de sua cong thuc!', 'loi')
        return redirect(url_for('dang_nhap'))

    with lay_ket_noi() as ket_noi:
        cong_thuc = ket_noi.execute('SELECT * FROM cong_thuc WHERE id = ?', (id,)).fetchone()

    if not cong_thuc:
        flash('Khong tim thay cong thuc!', 'loi')
        return redirect(url_for('trang_chu'))

    if cong_thuc['nguoi_tao'] != session['nguoi_dung_hien_tai']:
        flash('Ban khong co quyen sua cong thuc nay!', 'loi')
        return redirect(url_for('trang_chu'))

    if request.method == 'POST':
        ten_mon_an = request.form.get('ten_mon_an')
        nguyen_lieu = request.form.get('nguyen_lieu')
        buoc_thuc_hien = request.form.get('buoc_thuc_hien')
        hinh_anh = cong_thuc['hinh_anh']

        file_anh = request.files.get('hinh_anh')
        if file_anh and file_anh.filename != '':
            ten_file_an_hoan_hao = secure_filename(file_anh.filename)
            file_anh.save(os.path.join(app.config['UPLOAD_FOLDER'], ten_file_an_hoan_hao))
            hinh_anh = ten_file_an_hoan_hao

        with lay_ket_noi() as ket_noi:
            ket_noi.execute(
                'UPDATE cong_thuc SET ten_mon_an = ?, nguyen_lieu = ?, buoc_thuc_hien = ?, hinh_anh = ? WHERE id = ?',
                (ten_mon_an, nguyen_lieu, buoc_thuc_hien, hinh_anh, id)
            )
            ket_noi.commit()
        
        flash('Cap nhat cong thuc thanh cong!', 'thanh_cong')
        return redirect(url_for('trang_chu'))

    return render_template('form.html', cong_thuc=cong_thuc, tieu_de='Sua Cong Thuc')

@app.route('/xoa/<int:id>')
def xoa_cong_thuc(id):
    if 'nguoi_dung_hien_tai' not in session:
        flash('Ban phai dang nhap de xoa cong thuc!', 'loi')
        return redirect(url_for('dang_nhap'))

    with lay_ket_noi() as ket_noi:
        cong_thuc = ket_noi.execute('SELECT * FROM cong_thuc WHERE id = ?', (id,)).fetchone()
        
        if cong_thuc and cong_thuc['nguoi_tao'] == session['nguoi_dung_hien_tai']:
            ket_noi.execute('DELETE FROM cong_thuc WHERE id = ?', (id,))
            ket_noi.commit()
            flash('Da xoa cong thuc!', 'thanh_cong')
        else:
            flash('Khong co quyen xoa hoac khong tim thay!', 'loi')

    return redirect(url_for('trang_chu'))

if __name__ == '__main__':
    khoi_tao_co_so_du_lieu()
    app.run(debug=True, port=5001)