let allInventoryItems = [];


// ==========================================
// Load inventory from the server
// ==========================================

async function loadInventory() {

    try {

        const response = await fetch("/api/inventory");

        if (!response.ok) {
            throw new Error("Failed to load inventory");
        }

        allInventoryItems = await response.json();

        displayInventory(allInventoryItems);

    } catch (error) {

        console.error("Error loading inventory:", error);

    }
}


// ==========================================
// Display inventory in the table
// ==========================================

function displayInventory(items) {

    const tableBody =
        document.getElementById("inventory-table-body");

    tableBody.innerHTML = "";

    items.forEach(item => {

        const row = document.createElement("tr");

        row.innerHTML = `
            <td>${item.item_id}</td>

            <td>${item.item_name}</td>

            <td>${item.category}</td>

            <td>${item.current_stock}</td>

            <td>${item.minimum_stock}</td>

            <td>${item.location}</td>

            <td>
                <button
                    class="reorder-btn"
                    onclick="reorderItem('${item.item_id}')"
                >
                    Reorder
                </button>
            </td>
        `;

        tableBody.appendChild(row);

    });
}


// ==========================================
// Reorder button
// ==========================================

function reorderItem(itemId) {

    alert(`Reorder requested for ${itemId}`);

}


// ==========================================
// Open Add Item form
// ==========================================

const addItemButton =
    document.getElementById("addItemBtn");

const addItemModal =
    document.getElementById("addItemModal");


addItemButton.addEventListener("click", () => {

    addItemModal.style.display = "flex";

});


// ==========================================
// Close Add Item form
// ==========================================

const cancelItemButton =
    document.getElementById("cancelItemBtn");


cancelItemButton.addEventListener("click", () => {

    addItemModal.style.display = "none";

});


// ==========================================
// Save Item
// ==========================================

const saveItemButton =
    document.getElementById("saveItemBtn");


saveItemButton.addEventListener("click", async () => {

    const itemName =
        document.getElementById("itemName").value.trim();

    const category =
        document.getElementById("itemCategory").value;

    const currentStock =
        document.getElementById("currentStock").value;

    const minimumStock =
        document.getElementById("minimumStock").value;

    const location =
        document.getElementById("itemLocation").value.trim();


    // Check required fields

    if (
        !itemName ||
        currentStock === "" ||
        minimumStock === "" ||
        !location
    ) {

        alert("Please complete all fields.");

        return;

    }


    try {

        const response = await fetch("/api/inventory", {

            method: "POST",

            headers: {
                "Content-Type": "application/json"
            },

            body: JSON.stringify({

                item_name: itemName,

                category: category,

                current_stock: Number(currentStock),

                minimum_stock: Number(minimumStock),

                location: location

            })

        });


        const result = await response.json();


        if (!response.ok) {

            throw new Error(
                result.error || "Failed to add item"
            );

        }


        alert("Item added successfully!");


        // Close modal

        addItemModal.style.display = "none";


        // Clear form

        document.getElementById("itemName").value = "";

        document.getElementById("currentStock").value = "";

        document.getElementById("minimumStock").value = "";

        document.getElementById("itemLocation").value = "";


        // Reload inventory

        loadInventory();


    } catch (error) {

        console.error(error);

        alert(error.message);

    }

});


// ==========================================
// Search inventory
// ==========================================

const searchInput =
    document.getElementById("searchInput");


searchInput.addEventListener("input", () => {

    const searchTerm =
        searchInput.value.toLowerCase();


    const filteredItems =
        allInventoryItems.filter(item =>

            item.item_id.toLowerCase().includes(searchTerm) ||

            item.item_name.toLowerCase().includes(searchTerm) ||

            item.category.toLowerCase().includes(searchTerm) ||

            item.location.toLowerCase().includes(searchTerm)

        );


    displayInventory(filteredItems);

});


// ==========================================
// Category filter
// ==========================================

const categoryFilter =
    document.getElementById("categoryFilter");


categoryFilter.addEventListener("change", () => {

    const selectedCategory =
        categoryFilter.value;


    if (selectedCategory === "all") {

        displayInventory(allInventoryItems);

        return;

    }


    const filteredItems =
        allInventoryItems.filter(item =>
            item.category === selectedCategory
        );


    displayInventory(filteredItems);

});


// ==========================================
// Start application
// ==========================================

loadInventory();