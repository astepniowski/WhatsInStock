const Database = require("better-sqlite3");

const db = new Database("./data/whatsinstock.db");

// Enable foreign keys
db.pragma("foreign_keys = ON");

console.log("SQLite database connected.");

// Create inventory table
db.exec(`
    CREATE TABLE IF NOT EXISTS inventory (
        id INTEGER PRIMARY KEY AUTOINCREMENT,
        item_id TEXT UNIQUE NOT NULL,
        item_name TEXT NOT NULL,
        category TEXT NOT NULL,
        current_stock INTEGER NOT NULL,
        minimum_stock INTEGER NOT NULL,
        location TEXT NOT NULL
    )
`);

console.log("Inventory table ready.");

// Add sample inventory data
const insert = db.prepare(`
    INSERT OR IGNORE INTO inventory
    (item_id, item_name, category, current_stock, minimum_stock, location)
    VALUES (?, ?, ?, ?, ?, ?)
`);

const inventoryItems = [
    ["ITM-001", "Wireless Mouse", "Electronics", 2, 10, "Aisle 1"],
    ["ITM-014", "Notebook (Spiral)", "Office Supplies", 5, 20, "Aisle 2"],
    ["ITM-023", "AA Batteries (4 pack)", "Electronics", 3, 15, "Aisle 1"],
    ["ITM-037", "Printer Paper (500 ct)", "Office Supplies", 8, 25, "Aisle 3"],
    ["ITM-052", "USB-C Cable", "Electronics", 1, 10, "Aisle 1"]
];

const insertMany = db.transaction((items) => {
    for (const item of items) {
        insert.run(...item);
    }
});

insertMany(inventoryItems);

console.log("Sample inventory data loaded.");


// ==========================================
// LOCATIONS TABLE
// ==========================================

db.exec(`
    CREATE TABLE IF NOT EXISTS locations (
        id INTEGER PRIMARY KEY AUTOINCREMENT,
        location_id TEXT UNIQUE NOT NULL,
        location_name TEXT NOT NULL,
        building TEXT NOT NULL,
        floor TEXT NOT NULL,
        description TEXT
    )
`);

console.log("Locations table ready.");
module.exports = db;
