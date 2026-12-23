export const categories = {
    all: {
        title: "Stories worth staying in for.",
        subtitle: "Explore the best movies, imaginative anime, and series worth staying up for.",
    },
    movie: {
        title: "Best Movies to Watch.",
        subtitle: "Discover unforgettable films, award-winning performances, and stories worth sharing.",
    },
    anime: {
        title: "The Author's Dream.",
        subtitle: "Explore imaginative anime worlds, unforgettable characters, and stories that stay with you.",
    },
    series: {
        title: "Every Story Starts Here.",
        subtitle: "Discover your next favorite series, one unforgettable episode at a time.",
    },
};

export function categoryLabel(category) {
    if (category === "movie") return "Movie";
    if (category === "anime") return "Anime";
    return "Series";
}
