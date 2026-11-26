
import re
import pymysql

from flask import (
    Blueprint,
    flash,
    redirect,
    render_template,
    request,
    url_for,
    abort
)

from db import get_db


buku_bp = Blueprint("buku", __name__, url_prefix="/buku")


# Mengambil data dari form
def ambil_form():
    f = request.form

    return {
        "id_buku": f.get("id_buku", "").strip().upper(),
        "judul": f.get("judul", "").strip(),
        "pengarang": f.get("pengarang", "").strip(),
        "penerbit": f.get("penerbit", "").strip(),
        "tahun": f.get("tahun", "").strip(),
        "stok": f.get("stok", "").strip()
    }


# Validasi data buku
def validasi(b):
    errors = []

    if not re.fullmatch(r"B\d{3}", b["id_buku"]):
        errors.append("ID buku harus berformat Bxxx, contoh B008.")

    if not b["judul"]:
        errors.append("Judul buku wajib diisi.")

    if not b["pengarang"]:
        errors.append("Pengarang wajib diisi.")

    if not b["penerbit"]:
        errors.append("Penerbit wajib diisi.")

    try:
        tahun = int(b["tahun"])
        if tahun < 1000 or tahun > 9999:
            errors.append("Tahun harus antara 1000 sampai 9999.")
    except (ValueError, TypeError):
        errors.append("Tahun harus berupa angka.")

    try:
        stok = int(b["stok"])
        if stok < 0:
            errors.append("Stok tidak boleh kurang dari 0.")
    except (ValueError, TypeError):
        errors.append("Stok harus berupa angka.")

    return errors


# Menampilkan daftar buku
@buku_bp.route("/")
def index():
    db = get_db()
    cur = db.cursor()

    keyword = request.args.get("keyword", "").strip()

    if keyword:
        cur.execute("""
            SELECT *
            FROM buku
            WHERE id_buku LIKE %s
               OR judul LIKE %s
               OR pengarang LIKE %s
            ORDER BY id_buku
        """, (
            f"%{keyword}%",
            f"%{keyword}%",
            f"%{keyword}%"
        ))
    else:
        cur.execute("""
            SELECT *
            FROM buku
            ORDER BY id_buku
        """)

    buku = cur.fetchall()
    cur.close()

    return render_template(
        "buku/index.html",
        buku=buku,
        keyword=keyword
    )


# Menambahkan buku
@buku_bp.route("/tambah", methods=["GET", "POST"])
def tambah():
    buku = {
        "id_buku": "",
        "judul": "",
        "pengarang": "",
        "penerbit": "",
        "tahun": "",
        "stok": ""
    }

    errors = []

    if request.method == "POST":
        buku = ambil_form()
        errors = validasi(buku)

        if not errors:
            db = get_db()
            cur = db.cursor()

            try:
                cur.execute("""
                    INSERT INTO buku
                    (id_buku, judul, pengarang, penerbit, tahun_terbit, stok)
                    VALUES (%s, %s, %s, %s, %s, %s)
                """, (
                    buku["id_buku"],
                    buku["judul"],
                    buku["pengarang"],
                    buku["penerbit"],
                    int(buku["tahun"]),
                    int(buku["stok"])
                ))

                db.commit()
                flash("Data buku berhasil ditambahkan.", "success")
                return redirect(url_for("buku.index"))

            except pymysql.err.IntegrityError as e:
                db.rollback()

                if e.args[0] == 1062:
                    errors.append("ID buku sudah digunakan.")
                else:
                    errors.append("Data buku gagal ditambahkan.")

            finally:
                cur.close()

    return render_template(
        "buku/form.html",
        buku=buku,
        errors=errors,
        mode="tambah"
    )


# Mengedit buku
@buku_bp.route("/edit/<id_buku>", methods=["GET", "POST"])
def edit(id_buku):
    db = get_db()
    cur = db.cursor()

    cur.execute(
        "SELECT * FROM buku WHERE id_buku = %s",
        (id_buku,)
    )

    data = cur.fetchone()
    cur.close()

    if not data:
        abort(404)

    buku = dict(data)

    # Menyesuaikan nama kolom database dengan nama input form
    buku["tahun"] = buku.get("tahun_terbit", "")
    buku["id_buku"] = id_buku

    errors = []

    if request.method == "POST":
        form = ambil_form()
        form["id_buku"] = id_buku

        errors = validasi(form)

        if not errors:
            db = get_db()
            cur = db.cursor()

            try:
                cur.execute("""
                    UPDATE buku
                    SET judul = %s,
                        pengarang = %s,
                        penerbit = %s,
                        tahun_terbit = %s,
                        stok = %s
                    WHERE id_buku = %s
                """, (
                    form["judul"],
                    form["pengarang"],
                    form["penerbit"],
                    int(form["tahun"]),
                    int(form["stok"]),
                    id_buku
                ))

                db.commit()
                flash("Data buku berhasil diperbarui.", "success")
                return redirect(url_for("buku.index"))

            except Exception:
                db.rollback()
                errors.append("Data buku gagal diperbarui.")

            finally:
                cur.close()

        buku.update(form)

    return render_template(
        "buku/form.html",
        buku=buku,
        errors=errors,
        mode="edit"
    )


# Menghapus buku
@buku_bp.route("/hapus/<id_buku>", methods=["POST"])
def hapus(id_buku):
    db = get_db()
    cur = db.cursor()

    try:
        cur.execute(
            "DELETE FROM buku WHERE id_buku = %s",
            (id_buku,)
        )

        db.commit()
        flash("Data buku berhasil dihapus.", "success")

    except pymysql.err.IntegrityError as e:
        db.rollback()

        if e.args[0] == 1451:
            flash(
                "Buku tidak dapat dihapus karena memiliki riwayat peminjaman.",
                "danger"
            )
        else:
            flash("Data buku gagal dihapus.", "danger")

    finally:
        cur.close()

    return redirect(url_for("buku.index"))