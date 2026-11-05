const db = require("./data/database");
const express = require("express");
const path = require("path");

const app = express();
const PORT = 3000;


// ==========================================
// MIDDLEWARE
// ==========================================

app.use(express.static(path.join(__dirname, "public")));

app.use(express.json());


// ==========================================
// HTML PAGES
// ==========================================

// Dashboard
app.get("/", (req, res) => {
    res.sendFile(path.join(__dirname, "public", "index.html"));
});

// Inventory
app.get("/inventory", (req, res) => {
    res.sendFile(path.join(__dirname, "public", "inventory.html"));
});

// Locations
app.get("/locations", (req, res) => {
    res.sendFile(path.join(__dirname, "public", "locations.html"));
});

// Reports
app.get("/reports", (req, res) => {
    res.sendFile(path.join(__dirname, "public", "reports.html"));
});


// ==========================================
// INVENTORY API
// ==========================================

// GET all inventory
app.get("/api/inventory", (req, res) => {

    try {

        const items = db.prepare(`
            SELECT *
            FROM inventory
            ORDER BY item_id
        `).all();

        res.json(items);

    } catch (error) {

        console.error("Error loading inventory:", error);

        res.status(500).json({
            error: "Failed to load inventory"
        });

    }

});


// ==========================================
// ADD INVENTORY ITEM
// ==========================================

app.post("/api/inventory", (req, res) => {

    try {

        const {
            item_name,
            category,
            current_stock,
            minimum_stock,
            location
        } = req.body;


        if (
            !item_name ||
            !category ||
            current_stock === undefined ||
            minimum_stock === undefined ||
            !location
        ) {

            return res.status(400).json({
                error: "All inventory fields are required."
            });

        }


        const lastItem = db.prepare(`
            SELECT item_id
            FROM inventory
            ORDER BY id DESC
            LIMIT 1
        `).get();


        let nextNumber = 1;


        if (lastItem && lastItem.item_id) {

            const match =
                lastItem.item_id.match(/(\d+)$/);

            if (match) {
                nextNumber = Number(match[1]) + 1;
            }

        }


        const itemId =
            `ITM-${String(nextNumber).padStart(3, "0")}`;


        const result = db.prepare(`
            INSERT INTO inventory (
                item_id,
                item_name,
                category,
                current_stock,
                minimum_stock,
                location
            )
            VALUES (?, ?, ?, ?, ?, ?)
        `).run(
            itemId,
            item_name,
            category,
            Number(current_stock),
            Number(minimum_stock),
            location
        );


        const newItem = db.prepare(`
            SELECT *
            FROM inventory
            WHERE id = ?
        `).get(result.lastInsertRowid);


        res.status(201).json(newItem);


    } catch (error) {

        console.error("Error adding inventory:", error);

        res.status(500).json({
            error: "Failed to add inventory item."
        });

    }

});


// ==========================================
// EDIT INVENTORY ITEM
// ==========================================

app.put("/api/inventory/:id", (req, res) => {

    try {

        const id =
            Number(req.params.id);


        const {
            item_name,
            category,
            current_stock,
            minimum_stock,
            location
        } = req.body;


        if (
            !item_name ||
            !category ||
            current_stock === undefined ||
            minimum_stock === undefined ||
            !location
        ) {

            return res.status(400).json({
                error: "All inventory fields are required."
            });

        }


        const existingItem = db.prepare(`
            SELECT *
            FROM inventory
            WHERE id = ?
        `).get(id);


        if (!existingItem) {

            return res.status(404).json({
                error: "Inventory item not found."
            });

        }


        db.prepare(`
            UPDATE inventory
            SET
                item_name = ?,
                category = ?,
                current_stock = ?,
                minimum_stock = ?,
                location = ?
            WHERE id = ?
        `).run(
            item_name,
            category,
            Number(current_stock),
            Number(minimum_stock),
            location,
            id
        );


        const updatedItem = db.prepare(`
            SELECT *
            FROM inventory
            WHERE id = ?
        `).get(id);


        res.json(updatedItem);


    } catch (error) {

        console.error("Error updating inventory:", error);

        res.status(500).json({
            error: "Failed to update inventory item."
        });

    }

});


// ==========================================
// DELETE INVENTORY ITEM
// ==========================================

app.delete("/api/inventory/:id", (req, res) => {

    try {

        const id =
            Number(req.params.id);


        const item = db.prepare(`
            SELECT *
            FROM inventory
            WHERE id = ?
        `).get(id);


        if (!item) {

            return res.status(404).json({
                error: "Inventory item not found."
            });

        }


        db.prepare(`
            DELETE FROM inventory
            WHERE id = ?
        `).run(id);


        res.json({
            message: "Inventory item deleted successfully."
        });


    } catch (error) {

        console.error("Error deleting inventory:", error);

        res.status(500).json({
            error: "Failed to delete inventory item."
        });

    }

});


// ==========================================
// LOCATIONS API
// ==========================================

// GET all locations
app.get("/api/locations", (req, res) => {

    try {

        const locations = db.prepare(`
            SELECT *
            FROM locations
            ORDER BY location_id
        `).all();

        res.json(locations);

    } catch (error) {

        console.error("Error loading locations:", error);

        res.status(500).json({
            error: "Failed to load locations"
        });

    }

});


// ==========================================
// ADD LOCATION
// ==========================================

app.post("/api/locations", (req, res) => {

    try {

        const {
            location_id,
            location_name,
            building,
            floor,
            description
        } = req.body;


        if (
            !location_id ||
            !location_name ||
            !building ||
            !floor
        ) {

            return res.status(400).json({
                error: "Location ID, name, building, and floor are required."
            });

        }


        const existingLocation =
            db.prepare(`
                SELECT id
                FROM locations
                WHERE location_id = ?
            `).get(location_id);


        if (existingLocation) {

            return res.status(400).json({
                error: "A location with that Location ID already exists."
            });

        }


        const result =
            db.prepare(`
                INSERT INTO locations (
                    location_id,
                    location_name,
                    building,
                    floor,
                    description
                )
                VALUES (?, ?, ?, ?, ?)
            `).run(
                location_id,
                location_name,
                building,
                floor,
                description || ""
            );


        const newLocation =
            db.prepare(`
                SELECT *
                FROM locations
                WHERE id = ?
            `).get(result.lastInsertRowid);


        res.status(201).json(newLocation);


    } catch (error) {

        console.error("Error adding location:", error);

        res.status(500).json({
            error: "Failed to add location."
        });

    }

});


// ==========================================
// EDIT LOCATION
// ==========================================

app.put("/api/locations/:id", (req, res) => {

    try {

        const id =
            Number(req.params.id);


        const {
            location_id,
            location_name,
            building,
            floor,
            description
        } = req.body;


        if (
            !location_id ||
            !location_name ||
            !building ||
            !floor
        ) {

            return res.status(400).json({
                error: "Location ID, name, building, and floor are required."
            });

        }


        const existingLocation =
            db.prepare(`
                SELECT *
                FROM locations
                WHERE id = ?
            `).get(id);


        if (!existingLocation) {

            return res.status(404).json({
                error: "Location not found."
            });

        }


        const duplicate =
            db.prepare(`
                SELECT id
                FROM locations
                WHERE location_id = ?
                AND id != ?
            `).get(
                location_id,
                id
            );


        if (duplicate) {

            return res.status(400).json({
                error: "Another location already uses that Location ID."
            });

        }


        db.prepare(`
            UPDATE locations
            SET
                location_id = ?,
                location_name = ?,
                building = ?,
                floor = ?,
                description = ?
            WHERE id = ?
        `).run(
            location_id,
            location_name,
            building,
            floor,
            description || "",
            id
        );


        const updatedLocation =
            db.prepare(`
                SELECT *
                FROM locations
                WHERE id = ?
            `).get(id);


        res.json(updatedLocation);


    } catch (error) {

        console.error("Error updating location:", error);

        res.status(500).json({
            error: "Failed to update location."
        });

    }

});


// ==========================================
// DELETE LOCATION
// ==========================================

app.delete("/api/locations/:id", (req, res) => {

    try {

        const id =
            Number(req.params.id);


        // Find the location
        const location =
            db.prepare(`
                SELECT *
                FROM locations
                WHERE id = ?
            `).get(id);


        if (!location) {

            return res.status(404).json({
                error: "Location not found."
            });

        }


        // Check whether inventory is using this location
        const inventoryCount =
            db.prepare(`
                SELECT COUNT(*) AS count
                FROM inventory
                WHERE location = ?
            `).get(location.location_name);


        if (inventoryCount.count > 0) {

            return res.status(400).json({

                error:
                    `Cannot delete "${location.location_name}" because ${inventoryCount.count} inventory item(s) are currently assigned to it.`

            });

        }


        // Delete the location
        db.prepare(`
            DELETE FROM locations
            WHERE id = ?
        `).run(id);


        res.json({

            message:
                "Location deleted successfully."

        });


    } catch (error) {

        console.error(
            "Error deleting location:",
            error
        );


        res.status(500).json({

            error:
                "Failed to delete location."

        });

    }

});


// ==========================================
// START SERVER
// ==========================================

app.listen(PORT, () => {

    console.log(
        `WhatsInStock server running at http://localhost:${PORT}`
    );

});