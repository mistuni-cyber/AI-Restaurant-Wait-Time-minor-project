document.addEventListener("DOMContentLoaded", function () {

    // ==========================================
    // 1. LEAFLET MAP SETUP
    // ==========================================

    const mapElement = document.getElementById("restaurant-map");

    if (mapElement) {

        const map = L.map("restaurant-map", {
            zoomControl: false
        }).setView([21.1938, 81.3509], 13);


        // ==========================================
        // MAP TILE LAYER
        // ==========================================

        L.tileLayer(
            "https://{s}.tile.openstreetmap.org/{z}/{x}/{y}.png",
            {
                maxZoom: 19,
                attribution: "&copy; OpenStreetMap contributors"
            }
        ).addTo(map);


        // ==========================================
        // CUSTOM RESTAURANT PIN
        // ==========================================

        function createMapPin(status) {

            let color = "#22c55e";

            if (status === "wait") {
                color = "#eab308";
            }

            if (status === "busy") {
                color = "#ef4444";
            }

            return L.divIcon({

                className: "custom-map-pin",

                html: `
                    <div style="
                        background-color: ${color};
                        width: 18px;
                        height: 18px;
                        border-radius: 50%;
                        border: 3px solid #ffffff;
                        box-shadow: 0 4px 10px rgba(0,0,0,0.4);
                    "></div>
                `,

                iconSize: [24, 24],

                iconAnchor: [12, 12]
            });
        }


        // ==========================================
        // RESTAURANT DATA FROM FLASK
        // ==========================================

        const locations = window.liveRestaurantData || [

            {
                name: "Food Palace",
                lat: 21.1938,
                lng: 81.3509,
                address: "Bhilai, Chhattisgarh",
                wait: "Pending...",
                status: "wait",
                statusLabel: "Loading data..."
            }

        ];


        // ==========================================
        // STORE ALL MARKERS
        // ==========================================

        const markerMap = {};


        locations.forEach(function (loc) {

            const marker = L.marker(
                [loc.lat, loc.lng],
                {
                    icon: createMapPin(loc.status)
                }
            );


            // ==========================================
            // POPUP CONTENT
            // ==========================================

            const popupContent = `

                <div class="map-popup">

                    <h4>${loc.name}</h4>

                    <p>
                        📍 ${loc.address}
                    </p>

                    <p>
                        ⏱ Est. Wait:
                        <strong>${loc.wait}</strong>
                    </p>

                    <div class="map-popup-badge ${loc.status}">
                        ${loc.statusLabel}
                    </div>

                </div>

            `;


            marker.bindPopup(popupContent);


            // Save marker information
            markerMap[loc.name.toLowerCase()] = {

                marker: marker,

                lat: loc.lat,

                lng: loc.lng

            };

        });


        // ==========================================
        // ZOOM BASED PIN VISIBILITY
        // ==========================================

        function updateMarkerVisibility() {

            const currentZoom = map.getZoom();


            locations.forEach(function (loc) {

                const data =
                    markerMap[loc.name.toLowerCase()];


                if (!data) {
                    return;
                }


                /*
                    ZOOM LEVEL:

                    Below 14
                    → Pins hidden

                    14 or above
                    → Pins visible
                */


                if (currentZoom < 14) {

                    if (map.hasLayer(data.marker)) {

                        map.removeLayer(data.marker);

                    }

                } else {

                    if (!map.hasLayer(data.marker)) {

                        data.marker.addTo(map);

                    }

                }

            });

        }


        // Run when map first loads
        updateMarkerVisibility();


        // Run whenever user zooms
        map.on("zoomend", function () {

            updateMarkerVisibility();

        });


        // ==========================================
        // CUSTOM ZOOM IN BUTTON
        // ==========================================

        const zoomInBtn =
            document.getElementById("zoom-in");


        if (zoomInBtn) {

            zoomInBtn.addEventListener(
                "click",
                function () {

                    map.zoomIn();

                }
            );

        }


        // ==========================================
        // CUSTOM ZOOM OUT BUTTON
        // ==========================================

        const zoomOutBtn =
            document.getElementById("zoom-out");


        if (zoomOutBtn) {

            zoomOutBtn.addEventListener(
                "click",
                function () {

                    map.zoomOut();

                }
            );

        }


        // ==========================================
        // RESTAURANT SEARCH
        // ==========================================

        const searchInput =
            document.getElementById("map-search-input");


        if (searchInput) {

            searchInput.addEventListener(
                "input",
                function (event) {

                    const query =
                        event.target.value
                            .toLowerCase()
                            .trim();


                    // ==========================================
                    // EMPTY SEARCH
                    // ==========================================

                    if (!query) {

                        updateMarkerVisibility();

                        return;

                    }


                    // ==========================================
                    // FIND RESTAURANT
                    // ==========================================

                    const matchKey =
                        Object.keys(markerMap).find(
                            function (key) {

                                return key.includes(query);

                            }
                        );


                    // No restaurant found
                    if (!matchKey) {

                        return;

                    }


                    const target =
                        markerMap[matchKey];


                    // ==========================================
                    // MAKE SEARCHED PIN VISIBLE
                    // ==========================================

                    if (!map.hasLayer(target.marker)) {

                        target.marker.addTo(map);

                    }


                    // ==========================================
                    // SMOOTH FLY + ZOOM EFFECT
                    // ==========================================

                    map.flyTo(

                        [target.lat, target.lng],

                        15,

                        {
                            animate: true,

                            duration: 1.5,

                            easeLinearity: 0.25

                        }

                    );


                    // ==========================================
                    // OPEN POPUP AFTER ANIMATION
                    // ==========================================

                    map.once(
                        "moveend",
                        function () {

                            target.marker.openPopup();

                        }
                    );

                }
            );

        }


        // ==========================================
        // MARKER CLICK
        // ==========================================

        Object.keys(markerMap).forEach(
            function (key) {

                const data =
                    markerMap[key];


                data.marker.on(
                    "click",
                    function () {

                        map.flyTo(

                            [data.lat, data.lng],

                            Math.max(
                                map.getZoom(),
                                15
                            ),

                            {
                                animate: true,

                                duration: 0.8
                            }

                        );

                    }
                );

            }
        );

    }


    // ==========================================
    // 2. DYNAMIC PROGRESS BAR
    // ==========================================

    const progressBar =
        document.querySelector(".progress-bar");


    if (
        progressBar &&
        progressBar.dataset.width
    ) {

        progressBar.style.width =
            progressBar.dataset.width + "%";

    }


    // ==========================================
    // 3. OCCUPIED TABLE CALCULATION
    // ==========================================

    const occupiedInput =
        document.getElementById(
            "occupiedTables"
        );


    const availablePreview =
        document.getElementById(
            "availablePreview"
        );


    const dashboardAvailable =
        document.getElementById(
            "dashboardAvailableTables"
        );


    const progress =
        document.getElementById(
            "availabilityProgress"
        );


    if (
        occupiedInput &&
        availablePreview
    ) {

        const totalTables =
            parseInt(
                occupiedInput.max || 0
            );


        function updateAvailability() {

            let occupied =
                parseInt(
                    occupiedInput.value
                ) || 0;


            // Prevent negative value
            if (occupied < 0) {

                occupied = 0;

            }


            // Prevent occupied > total tables
            if (
                totalTables > 0 &&
                occupied > totalTables
            ) {

                occupied =
                    totalTables;

                occupiedInput.value =
                    totalTables;

            }


            // Calculate available tables
            const available =
                totalTables - occupied;


            // Update preview
            availablePreview.textContent =
                available;


            // Update dashboard value
            if (dashboardAvailable) {

                dashboardAvailable.textContent =
                    available;

            }


            // Update progress bar
            if (progress) {

                const percentage =
                    totalTables > 0

                        ? (
                            available /
                            totalTables
                        ) * 100

                        : 0;


                progress.style.width =
                    percentage + "%";

            }

        }


        occupiedInput.addEventListener(
            "input",
            updateAvailability
        );


        // Run once on page load
        updateAvailability();

    }


    // ==========================================
    // 4. FORM SUBMISSION PROTECTION
    // ==========================================

    const form =
        document.getElementById(
            "crowdForm"
        );


    if (form) {

        form.addEventListener(
            "submit",
            function () {

                const button =
                    form.querySelector(
                        "button[type='submit']"
                    );


                if (button) {

                    setTimeout(
                        function () {

                            button.textContent =
                                "Updating AI System...";


                            button.disabled =
                                true;

                        },
                        10
                    );

                }

            }
        );

    }


    // ==========================================
    // 5. AUTOMATIC TIMESTAMP CONVERSION
    // ==========================================

    const timestamps =
        document.querySelectorAll(
            ".timestamp"
        );


    timestamps.forEach(
        function (element) {

            const value =
                element.textContent.trim();


            if (!value) {

                return;

            }


            const date =
                new Date(
                    value.replace(
                        " ",
                        "T"
                    ) + "Z"
                );


            if (
                !isNaN(
                    date.getTime()
                )
            ) {

                element.textContent =
                    date.toLocaleString(
                        "en-IN",
                        {

                            day: "2-digit",

                            month: "short",

                            year: "numeric",

                            hour: "2-digit",

                            minute: "2-digit"

                        }
                    );

            }

        }
    );


    // ==========================================
    // 6. SMOOTH PAGE SCROLLING
    // ==========================================

    document
        .querySelectorAll(
            'a[href^="#"]'
        )
        .forEach(
            function (link) {

                link.addEventListener(
                    "click",
                    function (event) {

                        const target =
                            document.querySelector(
                                this.getAttribute(
                                    "href"
                                )
                            );


                        if (target) {

                            event.preventDefault();


                            target.scrollIntoView({

                                behavior: "smooth"

                            });

                        }

                    }
                );

            }
        );

});