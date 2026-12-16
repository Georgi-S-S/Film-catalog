
function filterMovies(category) {
    const movies = document.querySelectorAll(".movie");

    movies.forEach(movie => {
        if (category === "all" || movie.dataset.category === category) {
            movie.style.display = "block";
        } else {
            movie.style.display = "none";
        }
    });
}

function showInfo(title, description, trailerLink) {
    document.getElementById("modalTitle").textContent = title;
    document.getElementById("modalDescription").textContent = description;
    document.getElementById("trailer").href = trailerLink;
    document.getElementById("modal").style.display = "flex";
}

function closeModal() {
    document.getElementById("modal").style.display = "none";
}

function addFavorite(title) {
    const list = document.getElementById("favoriteList");
    const items = [...list.querySelectorAll("li")];

    if (items.some(item => item.dataset.title === title)) {
        alert("Този филм вече е добавен!");
        return;
    }

    const li = document.createElement("li");
    li.dataset.title = title;
    li.textContent = title + " ";

    const removeButton = document.createElement("button");
    removeButton.textContent = "Премахни";
    removeButton.onclick = () => li.remove();

    li.appendChild(removeButton);
    list.appendChild(li);
}

document.getElementById("search").addEventListener("input", function() {
    const searchText = this.value.toLowerCase();
    const movies = document.querySelectorAll(".movie");

    movies.forEach(movie => {
        const title = movie.dataset.title.toLowerCase();
        movie.style.display = title.includes(searchText) ? "block" : "none";
    });
});

window.onclick = function(event) {
    const modal = document.getElementById("modal");

    if (event.target === modal) {
        closeModal();
    }
};
