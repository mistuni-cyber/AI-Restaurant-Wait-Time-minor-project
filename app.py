from flask import (
    Flask,
    flash,
    redirect,
    render_template,
    request,
    url_for
)

from database import create_tables, get_db_connection

from ml.model import (
    get_crowd_level,
    get_recommendation,
    predict_wait_time
)


# =========================================================
# FLASK APP CONFIGURATION
# =========================================================

app = Flask(__name__)

app.secret_key = "restaurant-ai-demo-secret"

# Make sure database tables exist
create_tables()


# =========================================================
# HELPER FUNCTION
# GET LIVE DATA FOR ALL RESTAURANTS
# =========================================================

def get_all_restaurant_data():

    connection = get_db_connection()

    restaurants = connection.execute("""
        SELECT *
        FROM restaurants
        ORDER BY name
    """).fetchall()

    restaurant_data = []

    for restaurant in restaurants:

        # Get latest crowd update
        latest = connection.execute("""
            SELECT *
            FROM crowd_updates
            WHERE restaurant_id = ?
            ORDER BY timestamp DESC
            LIMIT 1
        """, (restaurant["id"],)).fetchone()

        wait_time = None
        crowd_level = "No Data"

        recommendation = {
            "label": "DATA NEEDED",
            "class": "unknown",
            "icon": "⚪",
            "message": "Waiting for crowd information."
        }

        available_tables = restaurant["total_tables"]

        if latest:

            # Calculate available tables
            available_tables = restaurant["total_tables"] - latest["occupied_tables"]

            if available_tables < 0:
                available_tables = 0

            # AI Wait Time Prediction
            wait_time = predict_wait_time(
                latest["people_inside"],
                restaurant["total_tables"],
                latest["occupied_tables"],
                latest["people_entered"],
                latest["people_left"],
                restaurant["average_stay_minutes"]
            )

            # Crowd Level
            crowd_level = get_crowd_level(
                latest["people_inside"],
                restaurant["total_tables"],
                latest["occupied_tables"]
            )

            # Recommendation
            recommendation = get_recommendation(
                wait_time,
                available_tables,
                latest["people_inside"],
                restaurant["total_tables"]
            )

        restaurant_data.append({
            "restaurant": restaurant,
            "latest": latest,
            "wait_time": wait_time,
            "crowd_level": crowd_level,
            "recommendation": recommendation,
            "available_tables": available_tables,
            "last_updated": latest["timestamp"] if latest else None
        })

    connection.close()

    return restaurant_data


# =========================================================
# HOME PAGE
# =========================================================

@app.route("/")
def index():

    restaurant_data = get_all_restaurant_data()

    return render_template(
        "index.html",
        restaurants=restaurant_data
    )


# =========================================================
# RESTAURANT DETAILS
# =========================================================

@app.route("/restaurant/<int:restaurant_id>")
def restaurant_details(restaurant_id):

    connection = get_db_connection()

    # Get restaurant
    restaurant = connection.execute("""
        SELECT *
        FROM restaurants
        WHERE id = ?
    """, (restaurant_id,)).fetchone()

    if restaurant is None:
        connection.close()
        return "Restaurant not found", 404

    # Get latest crowd data
    latest = connection.execute("""
        SELECT *
        FROM crowd_updates
        WHERE restaurant_id = ?
        ORDER BY timestamp DESC
        LIMIT 1
    """, (restaurant_id,)).fetchone()

    # Get history
    history = connection.execute("""
        SELECT *
        FROM crowd_updates
        WHERE restaurant_id = ?
        ORDER BY timestamp DESC
        LIMIT 10
    """, (restaurant_id,)).fetchall()

    connection.close()

    wait_time = None
    crowd_level = "No Data"

    recommendation = {
        "label": "DATA NEEDED",
        "class": "unknown",
        "icon": "⚪",
        "message": "Waiting for crowd information."
    }

    available_tables = restaurant["total_tables"]

    # =====================================================
    # CALCULATE LIVE DATA
    # =====================================================

    if latest:

        available_tables = (
            restaurant["total_tables"]
            - latest["occupied_tables"]
        )

        if available_tables < 0:
            available_tables = 0

        # AI wait time
        wait_time = predict_wait_time(
            latest["people_inside"],
            restaurant["total_tables"],
            latest["occupied_tables"],
            latest["people_entered"],
            latest["people_left"],
            restaurant["average_stay_minutes"]
        )

        # Crowd level
        crowd_level = get_crowd_level(
            latest["people_inside"],
            restaurant["total_tables"],
            latest["occupied_tables"]
        )

        # Recommendation
        recommendation = get_recommendation(
            wait_time,
            available_tables,
            latest["people_inside"],
            restaurant["total_tables"]
        )

    return render_template(
        "restaurant.html",
        restaurant=restaurant,
        latest=latest,
        history=history,
        wait_time=wait_time,
        crowd_level=crowd_level,
        recommendation=recommendation,
        available=available_tables
    )


# =========================================================
# OWNER DASHBOARD
# =========================================================

@app.route("/owner")
def owner_dashboard():

    connection = get_db_connection()

    # Get all restaurants
    restaurants = connection.execute("""
        SELECT *
        FROM restaurants
        ORDER BY name
    """).fetchall()

    connection.close()

    return render_template(
        "owner_dashboard.html",
        restaurants=restaurants
    )


# =========================================================
# ADD NEW RESTAURANT
# =========================================================

@app.route("/add-restaurant", methods=["POST"])
def add_restaurant():

    # -----------------------------------------------------
    # Get form data
    # -----------------------------------------------------

    try:

        name = request.form["name"].strip()
        address = request.form["address"].strip()

        latitude = float(request.form["latitude"])
        longitude = float(request.form["longitude"])

        total_tables = int(request.form["total_tables"])

        average_stay = int(
            request.form["average_stay_minutes"]
        )

    except (KeyError, ValueError):

        flash(
            "Please enter valid restaurant details.",
            "error"
        )

        return redirect(url_for("owner_dashboard"))

    # -----------------------------------------------------
    # Basic validation
    # -----------------------------------------------------

    if not name:

        flash(
            "Restaurant name is required.",
            "error"
        )

        return redirect(url_for("owner_dashboard"))

    if not address:

        flash(
            "Restaurant address is required.",
            "error"
        )

        return redirect(url_for("owner_dashboard"))

    if total_tables <= 0:

        flash(
            "Total tables must be greater than 0.",
            "error"
        )

        return redirect(url_for("owner_dashboard"))

    if average_stay <= 0:

        flash(
            "Average stay must be greater than 0.",
            "error"
        )

        return redirect(url_for("owner_dashboard"))

    # -----------------------------------------------------
    # Connect database
    # -----------------------------------------------------

    connection = get_db_connection()

    try:

        # -------------------------------------------------
        # Check duplicate restaurant name
        # -------------------------------------------------

        existing = connection.execute("""
            SELECT id
            FROM restaurants
            WHERE LOWER(name) = LOWER(?)
        """, (name,)).fetchone()

        if existing:

            flash(
                "A restaurant with this name already exists.",
                "error"
            )

            connection.close()

            return redirect(
                url_for("owner_dashboard")
            )

        # -------------------------------------------------
        # Insert restaurant
        # -------------------------------------------------

        connection.execute("""
            INSERT INTO restaurants
            (
                name,
                address,
                latitude,
                longitude,
                total_tables,
                average_stay_minutes
            )
            VALUES (?, ?, ?, ?, ?, ?)
        """, (
            name,
            address,
            latitude,
            longitude,
            total_tables,
            average_stay
        ))

        connection.commit()

        flash(
            f"✓ {name} added successfully!",
            "success"
        )

    except Exception as e:

        connection.rollback()

        flash(
            f"Database error: {str(e)}",
            "error"
        )

    finally:

        connection.close()

    return redirect(
        url_for("owner_dashboard")
    )


# =========================================================
# UPDATE RESTAURANT CROWD
# =========================================================

@app.route("/update-crowd", methods=["POST"])
def update_crowd():

    # -----------------------------------------------------
    # Get form data
    # -----------------------------------------------------

    try:

        restaurant_id = int(
            request.form.get("restaurant_id")
        )

        people_inside = int(
            request.form["people_inside"]
        )

        people_entered = int(
            request.form["people_entered"]
        )

        people_left = int(
            request.form["people_left"]
        )

        occupied_tables = int(
            request.form["occupied_tables"]
        )

        average_stay = int(
            request.form["average_stay_minutes"]
        )

    except (ValueError, KeyError, TypeError):

        flash(
            "Please enter valid numbers.",
            "error"
        )

        return redirect(
            url_for("owner_dashboard")
        )

    # -----------------------------------------------------
    # Validate values
    # -----------------------------------------------------

    if people_inside < 0:

        flash(
            "People inside cannot be negative.",
            "error"
        )

        return redirect(
            url_for("owner_dashboard")
        )

    if people_entered < 0:

        flash(
            "People entered cannot be negative.",
            "error"
        )

        return redirect(
            url_for("owner_dashboard")
        )

    if people_left < 0:

        flash(
            "People left cannot be negative.",
            "error"
        )

        return redirect(
            url_for("owner_dashboard")
        )

    if occupied_tables < 0:

        flash(
            "Occupied tables cannot be negative.",
            "error"
        )

        return redirect(
            url_for("owner_dashboard")
        )

    if average_stay <= 0:

        flash(
            "Average stay must be greater than 0.",
            "error"
        )

        return redirect(
            url_for("owner_dashboard")
        )

    # -----------------------------------------------------
    # Database connection
    # -----------------------------------------------------

    connection = get_db_connection()

    try:

        # -------------------------------------------------
        # Find restaurant
        # -------------------------------------------------

        restaurant = connection.execute("""
            SELECT *
            FROM restaurants
            WHERE id = ?
        """, (restaurant_id,)).fetchone()

        if restaurant is None:

            flash(
                "Restaurant not found.",
                "error"
            )

            return redirect(
                url_for("owner_dashboard")
            )

        # -------------------------------------------------
        # Validate occupied tables
        # -------------------------------------------------

        if occupied_tables > restaurant["total_tables"]:

            flash(
                f"Occupied tables cannot exceed total tables "
                f"({restaurant['total_tables']}).",
                "error"
            )

            return redirect(
                url_for("owner_dashboard")
            )

        # -------------------------------------------------
        # Calculate available tables
        # -------------------------------------------------

        available_tables = (
            restaurant["total_tables"]
            - occupied_tables
        )

        if available_tables < 0:
            available_tables = 0

        # -------------------------------------------------
        # Update average stay of restaurant
        # -------------------------------------------------

        connection.execute("""
            UPDATE restaurants
            SET average_stay_minutes = ?
            WHERE id = ?
        """, (
            average_stay,
            restaurant_id
        ))

        # -------------------------------------------------
        # Insert crowd update
        # -------------------------------------------------

        connection.execute("""
            INSERT INTO crowd_updates
            (
                restaurant_id,
                people_inside,
                people_entered,
                people_left,
                occupied_tables,
                available_tables
            )
            VALUES (?, ?, ?, ?, ?, ?)
        """, (
            restaurant_id,
            people_inside,
            people_entered,
            people_left,
            occupied_tables,
            available_tables
        ))

        # -------------------------------------------------
        # Save changes
        # -------------------------------------------------

        connection.commit()

        flash(
            "✓ Restaurant status updated successfully!",
            "success"
        )

    except Exception as e:

        connection.rollback()

        flash(
            f"Database error: {str(e)}",
            "error"
        )

    finally:

        connection.close()

    return redirect(
        url_for("owner_dashboard")
    )


# =========================================================
# RESTAURANTS LIST PAGE
# =========================================================

@app.route("/restaurants")
def restaurants():

    restaurant_data = get_all_restaurant_data()

    return render_template(
        "index.html",
        restaurants=restaurant_data
    )


# =========================================================
# LOGIN PAGE
# =========================================================

@app.route("/login")
def login():

    return render_template(
        "login.html"
    )


# =========================================================
# RUN SERVER
# =========================================================

if __name__ == "__main__":

    app.run(
        debug=True,
        host="127.0.0.1",
        port=5000
    )