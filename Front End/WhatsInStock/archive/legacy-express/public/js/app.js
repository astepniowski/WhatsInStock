// ==========================================
// WhatsInStock - App JavaScript
// ==========================================


// ==========================================
// GLOBAL VARIABLES
// ==========================================

let inventoryItems = [];

let editingItemId = null;


// ==========================================
// ELEMENTS
// ==========================================

const addItemButton =
    document.getElementById("addItemButton");

const addItemModal =
    document.getElementById("addItemModal");

const closeModal =
    document.getElementById("closeModal");

const cancelButton =
    document.getElementById("cancelButton");

const addItemForm =
    document.getElementById("addItemForm");

const searchInput =
    document.getElementById("searchInput");

const categoryFilter =
    document.getElementById("categoryFilter");

const inventoryTableBody =
    document.getElementById("inventoryTableBody");


// ==========================================
// ADD ITEM MODAL
// ==========================================

if (addItemButton) {

    addItemButton.addEventListener(
        "click",
        function () {

            addItemModal.style.display = "block";

        }
    );

}


if (closeModal) {

    closeModal.addEventListener(
        "click",
        function () {

            addItemModal.style.display = "none";

        }
    );

}


if (cancelButton) {

    cancelButton.addEventListener(
        "click",
        function () {

            addItemModal.style.display = "none";

        }
    );

}


// Close modal when clicking outside

window.addEventListener(
    "click",
    function (event) {

        if (event.target === addItemModal) {

            addItemModal.style.display = "none";

        }

    }
);


// ==========================================
// ADD ITEM
// ==========================================

if (addItemForm) {

    addItemForm.addEventListener(
        "submit",
        async function (event) {

            event.preventDefault();


            const itemName =
                document
                    .getElementById("itemName")
                    .value
                    .trim();


            const category =
                document
                    .getElementById("itemCategory")
                    .value;


            const currentStock =
                document
                    .getElementById("currentStock")
                    .value;


            const minimumStock =
                document
                    .getElementById("minimumStock")
                    .value;


            const location =
                document
                    .getElementById("location")
                    .value
                    .trim();


            if (
                !itemName ||
                !category ||
                currentStock === "" ||
                minimumStock === "" ||
                !location
            ) {

                alert(
                    "Please complete all fields."
                );

                return;

            }


            try {

                const response =
                    await fetch(
                        "/api/inventory",
                        {

                            method: "POST",

                            headers: {
                                "Content-Type":
                                    "application/json"
                            },

                            body: JSON.stringify({

                                item_name:
                                    itemName,

                                category:
                                    category,

                                current_stock:
                                    Number(currentStock),

                                minimum_stock:
                                    Number(minimumStock),

                                location:
                                    location

                            })

                        }
                    );


                const result =
                    await response.json();


                if (!response.ok) {

                    throw new Error(
                        result.error ||
                        "Failed to add item."
                    );

                }


                alert(
                    "Item added successfully!"
                );


                addItemForm.reset();


                addItemModal.style.display =
                    "none";


                await loadInventory();


            } catch (error) {

                console.error(
                    "Error adding item:",
                    error
                );


                alert(error.message);

            }

        }
    );

}


// ==========================================
// LOAD INVENTORY
// ==========================================

async function loadInventory() {

    try {

        const response =
            await fetch(
                "/api/inventory"
            );


        if (!response.ok) {

            throw new Error(
                "Failed to load inventory."
            );

        }


        inventoryItems =
            await response.json();


        displayInventory(
            inventoryItems
        );


    } catch (error) {

        console.error(
            "Error loading inventory:",
            error
        );

    }

}


// ==========================================
// DISPLAY INVENTORY
// ==========================================

function displayInventory(items) {

    if (!inventoryTableBody) {
        return;
    }


    inventoryTableBody.innerHTML = "";


    items.forEach(
        function (item) {

            const row =
                document.createElement("tr");


            row.innerHTML = `

                <td>
                    ${item.item_id}
                </td>

                <td>
                    ${item.item_name}
                </td>

                <td>
                    ${item.category}
                </td>

                <td>
                    ${item.current_stock}
                </td>

                <td>
                    ${item.minimum_stock}
                </td>

                <td>
                    ${item.location}
                </td>

                <td>

                    <button
                        class="edit-button"
                        onclick="editItem('${item.item_id}')"
                    >
                        Edit
                    </button>

                    <button
                        class="reorder-button"
                        onclick="reorderItem('${item.item_id}')"
                    >
                        Reorder
                    </button>

                </td>

            `;


            inventoryTableBody.appendChild(row);

        }
    );

}


// ==========================================
// SEARCH
// ==========================================

if (searchInput) {

    searchInput.addEventListener(
        "input",
        applyFilters
    );

}


// ==========================================
// CATEGORY FILTER
// ==========================================

if (categoryFilter) {

    categoryFilter.addEventListener(
        "change",
        applyFilters
    );

}


// ==========================================
// APPLY SEARCH + CATEGORY FILTER
// ==========================================

function applyFilters() {

    const searchTerm =
        searchInput
            ? searchInput.value
                .toLowerCase()
                .trim()
            : "";


    const selectedCategory =
        categoryFilter
            ? categoryFilter.value
            : "all";


    const filteredItems =
        inventoryItems.filter(
            function (item) {

                const matchesSearch =

                    item.item_id
                        .toLowerCase()
                        .includes(searchTerm)

                    ||

                    item.item_name
                        .toLowerCase()
                        .includes(searchTerm)

                    ||

                    item.category
                        .toLowerCase()
                        .includes(searchTerm)

                    ||

                    item.location
                        .toLowerCase()
                        .includes(searchTerm);


                const matchesCategory =

                    selectedCategory === "all"

                    ||

                    item.category ===
                        selectedCategory;


                return (
                    matchesSearch &&
                    matchesCategory
                );

            }
        );


    displayInventory(
        filteredItems
    );

}


// ==========================================
// EDIT ITEM
// ==========================================

async function editItem(itemId) {

    const item =
        inventoryItems.find(
            function (inventoryItem) {

                return (
                    inventoryItem.item_id ===
                    itemId
                );

            }
        );


    if (!item) {

        alert(
            "Inventory item not found."
        );

        return;

    }


    editingItemId =
        itemId;


    const itemName =
        prompt(
            "Item Name:",
            item.item_name
        );


    if (itemName === null) {
        return;
    }


    const category =
        prompt(
            "Category:",
            item.category
        );


    if (category === null) {
        return;
    }


    const currentStock =
        prompt(
            "Current Stock:",
            item.current_stock
        );


    if (currentStock === null) {
        return;
    }


    const minimumStock =
        prompt(
            "Minimum Stock:",
            item.minimum_stock
        );


    if (minimumStock === null) {
        return;
    }


    const location =
        prompt(
            "Location:",
            item.location
        );


    if (location === null) {
        return;
    }


    if (
        !itemName.trim() ||
        !category.trim() ||
        !location.trim()
    ) {

        alert(
            "All fields are required."
        );

        return;

    }


    try {

        const response =
            await fetch(
                `/api/inventory/${itemId}`,
                {

                    method: "PUT",

                    headers: {

                        "Content-Type":
                            "application/json"

                    },

                    body: JSON.stringify({

                        item_name:
                            itemName.trim(),

                        category:
                            category.trim(),

                        current_stock:
                            Number(currentStock),

                        minimum_stock:
                            Number(minimumStock),

                        location:
                            location.trim()

                    })

                }
            );


        const result =
            await response.json();


        if (!response.ok) {

            throw new Error(
                result.error ||
                "Failed to update item."
            );

        }


        alert(
            "Item updated successfully!"
        );


        await loadInventory();


    } catch (error) {

        console.error(
            "Error updating item:",
            error
        );


        alert(error.message);

    }

}


// ==========================================
// REORDER
// ==========================================

async function reorderItem(itemId) {

    try {

        const response =
            await fetch(
                `/api/inventory/${itemId}/reorder`,
                {

                    method: "POST",

                    headers: {
                        "Content-Type":
                            "application/json"
                    }

                }
            );


        const result =
            await response.json();


        if (!response.ok) {

            throw new Error(
                result.error ||
                "Failed to process reorder."
            );

        }


        alert(
            result.message
        );


    } catch (error) {

        console.error(
            "Error processing reorder:",
            error
        );


        alert(error.message);

    }

}


// ==========================================
// START APPLICATION
// ==========================================

loadInventory();