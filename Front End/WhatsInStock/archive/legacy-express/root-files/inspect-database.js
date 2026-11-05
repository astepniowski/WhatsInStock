const Database = require("better-sqlite3");

const db = new Database("./data/whatsinstock.db", {
    readonly: true
});

try {
    for (const table of ["inventory", "locations"]) {
        console.log("\n========== " + table.toUpperCase() + " ==========");

        const records = db.prepare(
            `SELECT * FROM "${table}" ORDER BY id`
        ).all();

        console.log(JSON.stringify(records, null, 2));
    }
} finally {
    db.close();
}
