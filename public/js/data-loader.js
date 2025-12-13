const DataLoader = {
    async loadFallacies() {
        try {
            const response = await fetch('data/logicalfallacy.json');
            const data = await response.json();
            return data.fallacies;
        } catch (error) {
            console.error('Error loading fallacies:', error);
            return [];
        }
    },

    async loadToulmin() {
        try {
            const response = await fetch('data/Toulmin.json');
            const data = await response.json();
            return data.toulmin_factors;
        } catch (error) {
            console.error('Error loading Toulmin data:', error);
            return [];
        }
    }
};
