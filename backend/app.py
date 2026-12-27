from flask import Flask, jsonify, request
from flask_cors import CORS
import psycopg2
from psycopg2.extras import RealDictCursor
from db import get_db_connection

app = Flask(__name__)
CORS(app, resources={
    r"/api/*": {
        "origins": [
            "http://localhost:5173",
            "http://127.0.0.1:5173",
            "https://blood-bank-management-api-w4uf.onrender.com"
        ]
    }
})
@app.route("/")
def home():
    return jsonify({"message": "Blood Bank API is running"})

@app.route("/api/health")
def health():
    try:
        conn = get_db_connection()
        cursor = conn.cursor()

        cursor.execute("SELECT current_database()")
        database = cursor.fetchone()[0]

        cursor.close()
        conn.close()

        return jsonify({
        "status": "success",
        "database": database
        })

    except Exception as e:
        return jsonify({
        "status": "error",
        "message": str(e)
        }), 500

@app.route("/api/donors")
def get_donors():
    try:
        conn = get_db_connection()
        cursor = conn.cursor(cursor_factory=RealDictCursor)

        cursor.execute("""
        SELECT
        d.donor_id,
        d.donor_name,
        d.age,
        d.gender,
        d.phone_number,
        d.address,
        bg.blood_group_name || bg.rh_factor AS blood_group
        FROM donor d
        JOIN blood_group bg
        ON d.blood_group_id = bg.blood_group_id
        ORDER BY d.donor_id
        """)

        donors = cursor.fetchall()

        cursor.close()
        conn.close()

        return jsonify(donors)

    except Exception as e:
        return jsonify({"error": str(e)}), 500

@app.route("/api/donors", methods=["POST"])
def add_donor():
    data = request.get_json()

    required = [
        "donor_name", "age", "gender",
        "blood_group_id", "phone_number", "address"
    ]

    if not data or any(field not in data or data[field] is None for field in required):
        return jsonify({"error": "All fields are required"}), 400

    conn = None

    try:
        conn = get_db_connection()

        with conn:
            with conn.cursor(cursor_factory=RealDictCursor) as cursor:
                cursor.execute("""
                    INSERT INTO donor
                    (donor_name, age, gender, blood_group_id, phone_number, address)
                    VALUES (%s, %s, %s, %s, %s, %s)
                    RETURNING *
                """, (
                    data["donor_name"],
                    data["age"],
                    data["gender"],
                    data["blood_group_id"],
                    data["phone_number"],
                    data["address"]
                ))

                donor = cursor.fetchone()

        return jsonify(donor), 201

    except psycopg2.Error:
        return jsonify({"error": "Invalid donor data or database operation failed"}), 400

    finally:
        if conn:
            conn.close()

@app.route("/api/donors/<int:donor_id>", methods=["PUT"])
def update_donor(donor_id):
    data = request.get_json()

    required = [
        "donor_name", "age", "gender",
        "blood_group_id", "phone_number", "address"
    ]

    if not data or any(field not in data or data[field] is None for field in required):
        return jsonify({"error": "All fields are required"}), 400

    conn = None

    try:
        conn = get_db_connection()

        with conn:
            with conn.cursor(cursor_factory=RealDictCursor) as cursor:
                cursor.execute("""
                    UPDATE donor
                    SET donor_name = %s,
                        age = %s,
                        gender = %s,
                        blood_group_id = %s,
                        phone_number = %s,
                        address = %s
                    WHERE donor_id = %s
                    RETURNING *
                """, (
                    data["donor_name"],
                    data["age"],
                    data["gender"],
                    data["blood_group_id"],
                    data["phone_number"],
                    data["address"],
                    donor_id
                ))

                donor = cursor.fetchone()

        if not donor:
            return jsonify({"error": "Donor not found"}), 404

        return jsonify(donor), 200

    except psycopg2.Error:
        return jsonify({"error": "Invalid donor data or database operation failed"}), 400

    finally:
        if conn:
            conn.close()

@app.route("/api/donors/<int:donor_id>", methods=["DELETE"])
def delete_donor(donor_id):
    conn = None

    try:
        conn = get_db_connection()

        with conn:
            with conn.cursor() as cursor:
                cursor.execute("""
                    DELETE FROM donor
                    WHERE donor_id = %s
                    RETURNING donor_id
                """, (donor_id,))

                deleted = cursor.fetchone()

        if not deleted:
            return jsonify({"error": "Donor not found"}), 404

        return jsonify({"message": "Donor deleted successfully"}), 200

    except psycopg2.IntegrityError:
        return jsonify({
            "error": "Cannot delete donor because donation records reference this donor"
        }), 409

    finally:
        if conn:
            conn.close()


@app.route("/api/blood-groups")
def get_blood_groups():
    try:
        conn = get_db_connection()
        cursor = conn.cursor(cursor_factory=RealDictCursor)

        cursor.execute("""
            SELECT
                blood_group_id,
                blood_group_name || rh_factor AS blood_group
            FROM blood_group
            ORDER BY blood_group_id
        """)

        groups = cursor.fetchall()
        cursor.close()
        conn.close()

        return jsonify(groups)

    except Exception as e:
        return jsonify({"error": str(e)}), 500


@app.route("/api/donations")
def get_donations():
    try:
        conn = get_db_connection()
        cursor = conn.cursor(cursor_factory=RealDictCursor)

        cursor.execute("""
            SELECT
                dn.donation_id,
                d.donor_name,
                bg.blood_group_name || bg.rh_factor AS blood_group,
                dn.donation_date,
                dn.quantity_ml
            FROM donation dn
            JOIN donor d ON dn.donor_id = d.donor_id
            JOIN blood_group bg ON dn.blood_group_id = bg.blood_group_id
            ORDER BY dn.donation_id
        """)

        donations = cursor.fetchall()
        cursor.close()
        conn.close()

        return jsonify(donations)

    except Exception as e:
        return jsonify({"error": str(e)}), 500


@app.route("/api/donations", methods=["POST"])
def add_donation():
    data = request.get_json()

    try:
        conn = get_db_connection()
        cursor = conn.cursor(cursor_factory=RealDictCursor)

        cursor.execute("""
            INSERT INTO donation
            (donor_id, blood_group_id, quantity_ml)
            VALUES (%s, %s, %s)
            RETURNING *
        """, (
            data["donor_id"],
            data["blood_group_id"],
            data["quantity_ml"]
        ))

        donation = cursor.fetchone()
        conn.commit()

        cursor.close()
        conn.close()

        return jsonify(donation), 201

    except Exception as e:
        conn.rollback()
        conn.close()
        return jsonify({"error": str(e)}), 400


@app.route("/api/hospitals")
def get_hospitals():
    try:
        conn = get_db_connection()
        cursor = conn.cursor(cursor_factory=RealDictCursor)

        cursor.execute("""
            SELECT *
            FROM hospital
            ORDER BY hospital_id
        """)

        hospitals = cursor.fetchall()
        cursor.close()
        conn.close()

        return jsonify(hospitals)

    except Exception as e:
        return jsonify({"error": str(e)}), 500


@app.route("/api/hospitals", methods=["POST"])
def add_hospital():
    data = request.get_json()

    try:
        conn = get_db_connection()
        cursor = conn.cursor(cursor_factory=RealDictCursor)

        cursor.execute("""
            INSERT INTO hospital (hospital_name, phone_number, address)
            VALUES (%s, %s, %s)
            RETURNING *
        """, (
            data["hospital_name"],
            data["phone_number"],
            data["address"]
        ))

        hospital = cursor.fetchone()
        conn.commit()
        cursor.close()
        conn.close()

        return jsonify(hospital), 201

    except Exception as e:
        conn.rollback()
        conn.close()
        return jsonify({"error": str(e)}), 400

@app.route("/api/recipients")
def get_recipients():
    try:
        conn = get_db_connection()
        cursor = conn.cursor(cursor_factory=RealDictCursor)

        cursor.execute("""
            SELECT *
            FROM recipient
            ORDER BY recipient_id
        """)

        recipients = cursor.fetchall()
        cursor.close()
        conn.close()

        return jsonify(recipients)

    except Exception as e:
        return jsonify({"error": str(e)}), 500


@app.route("/api/recipients", methods=["POST"])
def add_recipient():
    data = request.get_json()

    try:
        conn = get_db_connection()
        cursor = conn.cursor(cursor_factory=RealDictCursor)

        cursor.execute("""
            INSERT INTO recipient
            (recipient_name, age, gender, phone_number)
            VALUES (%s, %s, %s, %s)
            RETURNING *
        """, (
            data["recipient_name"],
            data["age"],
            data["gender"],
            data.get("phone_number")
        ))

        recipient = cursor.fetchone()
        conn.commit()

        cursor.close()
        conn.close()

        return jsonify(recipient), 201

    except Exception as e:
        conn.rollback()
        conn.close()
        return jsonify({"error": str(e)}), 400

# BLOOD STOCK API
@app.route("/api/blood-stock")
def get_blood_stock():
    try:
        conn = get_db_connection()
        cursor = conn.cursor(cursor_factory=RealDictCursor)

        cursor.execute("""
            SELECT
                bs.stock_id,
                bs.donation_id,
                d.donor_name,
                bg.blood_group_name || bg.rh_factor AS blood_group,
                bs.available_quantity_ml,
                bs.storage_date,
                bs.expiry_date
            FROM blood_stock bs
            JOIN donation dn ON bs.donation_id = dn.donation_id
            JOIN donor d ON dn.donor_id = d.donor_id
            JOIN blood_group bg ON bs.blood_group_id = bg.blood_group_id
            ORDER BY bs.stock_id
        """)

        stock = cursor.fetchall()
        cursor.close()
        conn.close()

        return jsonify(stock)

    except Exception as e:
        return jsonify({"error": str(e)}), 500


@app.route("/api/blood-stock", methods=["POST"])
def add_blood_stock():
    data = request.get_json()

    try:
        conn = get_db_connection()
        cursor = conn.cursor(cursor_factory=RealDictCursor)

        cursor.execute("""
            INSERT INTO blood_stock
            (donation_id, blood_group_id, available_quantity_ml, expiry_date)
            VALUES (%s, %s, %s, %s)
            RETURNING *
        """, (
            data["donation_id"],
            data["blood_group_id"],
            data["available_quantity_ml"],
            data["expiry_date"]
        ))

        stock = cursor.fetchone()
        conn.commit()

        cursor.close()
        conn.close()

        return jsonify(stock), 201

    except Exception as e:
        conn.rollback()
        conn.close()
        return jsonify({"error": str(e)}), 400

@app.route("/api/blood-requests")
def get_blood_requests():
    try:
        conn = get_db_connection()
        cursor = conn.cursor(cursor_factory=RealDictCursor)

        cursor.execute("""
            SELECT
                br.request_id,
                h.hospital_name,
                r.recipient_name,
                bg.blood_group_name || bg.rh_factor AS blood_group,
                br.requested_quantity_ml,
                br.request_date,
                br.request_status
            FROM blood_request br
            JOIN hospital h ON br.hospital_id = h.hospital_id
            JOIN recipient r ON br.recipient_id = r.recipient_id
            JOIN blood_group bg ON br.blood_group_id = bg.blood_group_id
            ORDER BY br.request_id
        """)

        requests = cursor.fetchall()
        cursor.close()
        conn.close()

        return jsonify(requests)

    except Exception as e:
        return jsonify({"error": str(e)}), 500


@app.route("/api/blood-requests", methods=["POST"])
def add_blood_request():
    data = request.get_json()

    try:
        conn = get_db_connection()
        cursor = conn.cursor(cursor_factory=RealDictCursor)

        cursor.execute("""
            INSERT INTO blood_request
            (hospital_id, recipient_id, blood_group_id, requested_quantity_ml)
            VALUES (%s, %s, %s, %s)
            RETURNING *
        """, (
            data["hospital_id"],
            data["recipient_id"],
            data["blood_group_id"],
            data["requested_quantity_ml"]
        ))

        blood_request = cursor.fetchone()
        conn.commit()

        cursor.close()
        conn.close()

        return jsonify(blood_request), 201

    except Exception as e:
        conn.rollback()
        conn.close()
        return jsonify({"error": str(e)}), 400


@app.route("/api/blood-requests/<int:request_id>/status", methods=["PUT"])
def update_request_status(request_id):
    data = request.get_json()
    status = data.get("request_status")

    allowed_statuses = [
        "Pending", "Approved", "Rejected",
        "Partially Fulfilled", "Fulfilled", "Cancelled"
    ]

    if status not in allowed_statuses:
        return jsonify({"error": "Invalid request status"}), 400

    try:
        conn = get_db_connection()
        cursor = conn.cursor(cursor_factory=RealDictCursor)

        cursor.execute("""
            UPDATE blood_request
            SET request_status = %s
            WHERE request_id = %s
            RETURNING *
        """, (status, request_id))

        updated_request = cursor.fetchone()
        conn.commit()

        cursor.close()
        conn.close()

        if updated_request is None:
            return jsonify({"error": "Request not found"}), 404

        return jsonify(updated_request)

    except Exception as e:
        conn.rollback()
        conn.close()
        return jsonify({"error": str(e)}), 500


@app.route("/api/blood-issues")
def get_blood_issues():
    try:
        conn = get_db_connection()
        cursor = conn.cursor(cursor_factory=RealDictCursor)

        cursor.execute("""
            SELECT
                bi.issue_id,
                bi.request_id,
                r.recipient_name,
                h.hospital_name,
                bg.blood_group_name || bg.rh_factor AS blood_group,
                bi.stock_id,
                bi.issued_quantity_ml,
                bi.issue_date
            FROM blood_issue bi
            JOIN blood_request br ON bi.request_id = br.request_id
            JOIN recipient r ON br.recipient_id = r.recipient_id
            JOIN hospital h ON br.hospital_id = h.hospital_id
            JOIN blood_group bg ON br.blood_group_id = bg.blood_group_id
            ORDER BY bi.issue_id
        """)

        issues = cursor.fetchall()
        cursor.close()
        conn.close()

        return jsonify(issues)

    except Exception as e:
        return jsonify({"error": str(e)}), 500


@app.route("/api/blood-issues", methods=["POST"])
def add_blood_issue():
    data = request.get_json()

    try:
        conn = get_db_connection()
        cursor = conn.cursor(cursor_factory=RealDictCursor)

        with conn:
            cursor.execute("""
                SELECT
                    request_id,
                    blood_group_id,
                    requested_quantity_ml,
                        request_status

                FROM blood_request
                WHERE request_id = %s
                FOR UPDATE
            """, (data["request_id"],))

            blood_request = cursor.fetchone()

            if not blood_request:
                cursor.close()
                conn.close()
                return jsonify({"error": "Blood request not found"}), 404

            if blood_request["request_status"] not in ["Approved", "Partially Fulfilled"]:
                cursor.close()
                conn.close()
                return jsonify({
                    "error": "Request must be approved before issuing blood"
                }), 400

            cursor.execute("""
    SELECT COALESCE(SUM(issued_quantity_ml), 0) AS already_issued
                FROM blood_issue
                WHERE request_id = %s
            """, (data["request_id"],))

            already_issued = cursor.fetchone()["already_issued"]

            remaining = blood_request["requested_quantity_ml"] - already_issued

            quantity = data["issued_quantity_ml"]

            if quantity <= 0 or quantity > remaining:
                cursor.close()
                conn.close()
                return jsonify({"error": "Invalid issue quantity"}), 400

            cursor.execute("""
                SELECT stock_id, available_quantity_ml
                FROM blood_stock
                WHERE stock_id = %s
                  AND blood_group_id = %s
                  AND available_quantity_ml >= %s
                  AND expiry_date > CURRENT_DATE
                FOR UPDATE
            """, (
                data["stock_id"],
                blood_request["blood_group_id"],
                quantity
            ))

            stock = cursor.fetchone()

            if not stock:
                cursor.close()
                conn.close()
                return jsonify({
                    "error": "Insufficient, expired or incompatible stock"
                }), 400

            cursor.execute("""
                INSERT INTO blood_issue
                (request_id, stock_id, issued_quantity_ml)
                VALUES (%s, %s, %s)
                RETURNING *
            """, (
                data["request_id"],
                data["stock_id"],
                quantity
            ))

            issue = cursor.fetchone()

            cursor.execute("""
                UPDATE blood_stock
                SET available_quantity_ml = available_quantity_ml - %s
                WHERE stock_id = %s
            """, (quantity, data["stock_id"]))

            new_total = already_issued + quantity

            if new_total == blood_request["requested_quantity_ml"]:
                new_status = "Fulfilled"
            else:
                new_status = "Partially Fulfilled"

            cursor.execute("""
                UPDATE blood_request
                SET request_status = %s
                WHERE request_id = %s
            """, (new_status, data["request_id"]))

        cursor.close()
        conn.close()

        return jsonify(issue), 201

    except Exception as e:
        conn.rollback()
        conn.close()
        return jsonify({"error": str(e)}), 400


# Total blood donated by each donor
@app.route("/api/reports/donations-by-donor")
def donations_by_donor():
    conn = None
    try:
        conn = get_db_connection()
        cursor = conn.cursor(cursor_factory=RealDictCursor)

        cursor.execute("""
            SELECT d.donor_id,
                   d.donor_name,
                   SUM(dn.quantity_ml) AS total_donated
            FROM donor d
            JOIN donation dn ON d.donor_id = dn.donor_id
            GROUP BY d.donor_id, d.donor_name
            ORDER BY total_donated DESC
        """)

        result = cursor.fetchall()
        cursor.close()

        return jsonify(result)

    except Exception as e:
        return jsonify({"error": str(e)}), 500

    finally:
        if conn:
            conn.close()


# Available blood quantity by blood group
@app.route("/api/reports/stock-by-group")
def stock_by_group():
    conn = None
    try:
        conn = get_db_connection()
        cursor = conn.cursor(cursor_factory=RealDictCursor)

        cursor.execute("""
            SELECT bg.blood_group_name || bg.rh_factor AS blood_group,
                   SUM(bs.available_quantity_ml) AS total_stock
            FROM blood_stock bs
            JOIN blood_group bg
                ON bs.blood_group_id = bg.blood_group_id
            GROUP BY bg.blood_group_id,
                     bg.blood_group_name,
                     bg.rh_factor
            ORDER BY blood_group
        """)

        result = cursor.fetchall()
        cursor.close()

        return jsonify(result)

    except Exception as e:
        return jsonify({"error": str(e)}), 500

    finally:
        if conn:
            conn.close()


# Donors who have never donated blood
@app.route("/api/reports/donors-without-donations")
def donors_without_donations():
    conn = None
    try:
        conn = get_db_connection()
        cursor = conn.cursor(cursor_factory=RealDictCursor)

        cursor.execute("""
            SELECT *
            FROM donor d
            WHERE NOT EXISTS (
                SELECT 1
                FROM donation dn
                WHERE dn.donor_id = d.donor_id
            )
        """)

        result = cursor.fetchall()
        cursor.close()

        return jsonify(result)

    except Exception as e:
        return jsonify({"error": str(e)}), 500

    finally:
        if conn:
            conn.close()


# Donations greater than average quantity
@app.route("/api/reports/above-average-donations")
def above_average_donations():
    conn = None
    try:
        conn = get_db_connection()
        cursor = conn.cursor(cursor_factory=RealDictCursor)

        cursor.execute("""
            SELECT *
            FROM donation
            WHERE quantity_ml > (
                SELECT AVG(quantity_ml)
                FROM donation
            )
            ORDER BY quantity_ml DESC
        """)

        result = cursor.fetchall()
        cursor.close()

        return jsonify(result)

    except Exception as e:
        return jsonify({"error": str(e)}), 500

    finally:
        if conn:
            conn.close()


# Hospital request counts
@app.route("/api/reports/hospital-request-counts")
def hospital_request_counts():
    conn = None
    try:
        conn = get_db_connection()
        cursor = conn.cursor(cursor_factory=RealDictCursor)

        cursor.execute("""
            SELECT h.hospital_id,
                   h.hospital_name,
                   COUNT(br.request_id) AS total_requests
            FROM hospital h
            LEFT JOIN blood_request br
                ON h.hospital_id = br.hospital_id
            GROUP BY h.hospital_id, h.hospital_name
            ORDER BY total_requests DESC
        """)

        result = cursor.fetchall()
        cursor.close()

        return jsonify(result)

    except Exception as e:
        return jsonify({"error": str(e)}), 500

    finally:
        if conn:
            conn.close()


# Stock expiring within the next 30 days
@app.route("/api/reports/expiring-stock")
def expiring_stock():
    conn = None
    try:
        conn = get_db_connection()
        cursor = conn.cursor(cursor_factory=RealDictCursor)

        cursor.execute("""
            SELECT *
            FROM blood_stock
            WHERE expiry_date > CURRENT_DATE
  AND expiry_date <= CURRENT_DATE + INTERVAL '30 days'
            ORDER BY expiry_date
        """)

        result = cursor.fetchall()
        cursor.close()

        return jsonify(result)

    except Exception as e:
        return jsonify({"error": str(e)}), 500

    finally:
        if conn:
            conn.close()


# Fully fulfilled blood requests
@app.route("/api/reports/fulfilled-requests")
def fulfilled_requests():
    conn = None
    try:
        conn = get_db_connection()
        cursor = conn.cursor(cursor_factory=RealDictCursor)

        cursor.execute("""
            SELECT br.request_id,
                   r.recipient_name,
                   br.requested_quantity_ml,
                   SUM(bi.issued_quantity_ml) AS total_issued
            FROM blood_request br
            JOIN recipient r
                ON br.recipient_id = r.recipient_id
            JOIN blood_issue bi
                ON br.request_id = bi.request_id
            GROUP BY br.request_id,
                     r.recipient_name,
                     br.requested_quantity_ml
            HAVING SUM(bi.issued_quantity_ml) >= br.requested_quantity_ml
        """)

        result = cursor.fetchall()
        cursor.close()

        return jsonify(result)

    except Exception as e:
        return jsonify({"error": str(e)}), 500

    finally:
        if conn:
            conn.close()

# Requests and their issued quantities
@app.route("/api/reports/request-fulfillment")
def request_fulfillment():
    conn = None
    try:
        conn = get_db_connection()

        with conn.cursor(cursor_factory=RealDictCursor) as cursor:
            cursor.execute("""
                SELECT br.request_id,
                       br.requested_quantity_ml,
                       COALESCE(SUM(bi.issued_quantity_ml), 0)
                           AS issued_quantity
                FROM blood_request br
                LEFT JOIN blood_issue bi
                    ON br.request_id = bi.request_id
                GROUP BY br.request_id
                ORDER BY br.request_id
            """)

            result = cursor.fetchall()

        return jsonify(result)

    except Exception as e:
        return jsonify({"error": str(e)}), 500

    finally:
        if conn:
            conn.close()


# Pending blood requests
@app.route("/api/reports/pending-requests")
def pending_requests():
    conn = None
    try:
        conn = get_db_connection()

        with conn.cursor(cursor_factory=RealDictCursor) as cursor:
            cursor.execute("""
                SELECT *
                FROM blood_request
                WHERE request_status = 'Pending'
                ORDER BY request_date DESC
            """)

            result = cursor.fetchall()

        return jsonify(result)

    except Exception as e:
        return jsonify({"error": str(e)}), 500

    finally:
        if conn:
            conn.close()

if __name__ == "__main__":
    app.run(debug=True, port=5000)
