
from flask import Blueprint, render_template, request, redirect, url_for, flash
from db import get_db

peminjaman_bp = Blueprint(
    "peminjaman", __name__, url_prefix="/peminjaman"
)


@peminjaman_bp.route("/")
def index():
    db = get_db()
    status = request.args.get("status", "").lower()

    query = """
        SELECT p.*, a.nama, b.judul
        FROM peminjaman p
        INNER JOIN anggota a ON p.id_anggota = a.id_anggota
        INNER JOIN buku b ON p.id_buku = b.id_buku
    """

    if status:
        query += " WHERE p.status = %s"

    query += " ORDER BY p.tgl_pinjam DESC"

    with db.cursor() as cursor:
        if status:
            cursor.execute(query, (status,))
        else:
            cursor.execute(query)

        daftar_pinjam = cursor.fetchall()

    return render_template(
        "peminjaman/index.html",
        peminjaman=daftar_pinjam,
        status=status
    )


@peminjaman_bp.route("/tambah", methods=["GET", "POST"])
def tambah():
    db = get_db()

    if request.method == "POST":
        data = request.form

        try:
            with db.cursor() as cursor:
                cursor.execute("""
                    UPDATE buku
                    SET stok = stok - 1
                    WHERE id_buku = %s AND stok > 0
                """, (data.get("id_buku"),))

                if cursor.rowcount == 0:
                    raise ValueError("Stok buku tidak tersedia.")

                cursor.execute("""
                    INSERT INTO peminjaman
                    (id_anggota, id_buku, tgl_pinjam, tgl_kembali, status)
                    VALUES (%s, %s, %s, NULL, 'dipinjam')
                """, (
                    data.get("id_anggota"),
                    data.get("id_buku"),
                    data.get("tgl_pinjam")
                ))

            db.commit()
            flash("Peminjaman berhasil dicatat.", "success")
            return redirect(url_for("peminjaman.index"))

        except Exception as e:
            db.rollback()
            flash(f"Gagal mencatat peminjaman: {e}", "danger")

    with db.cursor() as cursor:
        cursor.execute("SELECT * FROM anggota ORDER BY nama")
        anggota = cursor.fetchall()

        cursor.execute("SELECT * FROM buku WHERE stok > 0 ORDER BY judul")
        buku = cursor.fetchall()

    return render_template(
        "peminjaman/form.html",
        anggota=anggota,
        buku=buku
    )


@peminjaman_bp.route("/kembali/<int:id_pinjam>", methods=["POST"])
def kembali(id_pinjam):
    db = get_db()

    try:
        with db.cursor() as cursor:
            cursor.execute("""
                SELECT id_buku, status
                FROM peminjaman
                WHERE id_pinjam = %s
                FOR UPDATE
            """, (id_pinjam,))

            data = cursor.fetchone()

            if data is None:
                flash("Data peminjaman tidak ditemukan.", "danger")

            elif data["status"] == "dipinjam":
                cursor.execute("""
                    UPDATE peminjaman
                    SET status = 'kembali',
                        tgl_kembali = CURDATE()
                    WHERE id_pinjam = %s
                """, (id_pinjam,))

                cursor.execute("""
                    UPDATE buku
                    SET stok = stok + 1
                    WHERE id_buku = %s
                """, (data["id_buku"],))

                flash("Buku berhasil dikembalikan.", "success")

            else:
                flash("Buku ini sudah dikembalikan.", "warning")

        db.commit()

    except Exception as e:
        db.rollback()
        flash(f"Gagal memproses pengembalian: {e}", "danger")

    return redirect(url_for("peminjaman.index"))


@peminjaman_bp.route("/hapus/<int:id_pinjam>", methods=["POST"])
def hapus(id_pinjam):
    db = get_db()

    try:
        with db.cursor() as cursor:
            cursor.execute("""
                SELECT id_buku, status
                FROM peminjaman
                WHERE id_pinjam = %s
                FOR UPDATE
            """, (id_pinjam,))

            data = cursor.fetchone()

            if data is None:
                flash("Data peminjaman tidak ditemukan.", "danger")

            else:
                if data["status"] == "dipinjam":
                    cursor.execute("""
                        UPDATE buku
                        SET stok = stok + 1
                        WHERE id_buku = %s
                    """, (data["id_buku"],))

                cursor.execute("""
                    DELETE FROM peminjaman
                    WHERE id_pinjam = %s
                """, (id_pinjam,))

                flash("Data peminjaman berhasil dihapus.", "success")

        db.commit()

    except Exception as e:
        db.rollback()
        flash(f"Gagal menghapus data: {e}", "danger")

    return redirect(url_for("peminjaman.index"))