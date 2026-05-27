/**
 * Live Score Calculator for Orthopaedic Registry CRF (DASH & LEFS)
 * Designed for clean integration with Tabler (Bootstrap-based) templates.
 * Uses secure input querying, validation, and safe DOM manipulation (textContent).
 */

(function () {
    'use strict';

    // Constants for Score Ranges
    const DASH_ITEMS_COUNT = 30;
    const DASH_MIN_REQUIRED = 27;
    const DASH_MIN_VAL = 1;
    const DASH_MAX_VAL = 5;

    const LEFS_ITEMS_COUNT = 20;
    const LEFS_MIN_VAL = 0;
    const LEFS_MAX_VAL = 4;

    /**
     * Calculates the DASH score.
     * Formula: (((sum of n completed responses) / n) - 1) * 25
     * Requires at least 27 of 30 items completed.
     * 
     * Supports both Radio Button groups and numeric Select/Input elements.
     */
    function calculateDASH() {
        let completedSum = 0;
        let completedCount = 0;

        for (let i = 1; i <= DASH_ITEMS_COUNT; i++) {
            let value = null;

            // 1. Try to find checked radio button: input[name="dash_item_X"]:checked
            const checkedRadio = document.querySelector(`input[name="dash_item_${i}"]:checked`);
            if (checkedRadio) {
                value = parseInt(checkedRadio.value, 10);
            } else {
                // 2. Fallback to select or number input: #dash_item_X
                const textInput = document.querySelector(`#dash_item_${i}`);
                if (textInput && textInput.value !== "") {
                    value = parseInt(textInput.value, 10);
                }
            }

            // Secure validation: check if value is integer and within valid bounds (1 - 5)
            if (value !== null && !isNaN(value) && Number.isInteger(value)) {
                if (value >= DASH_MIN_VAL && value <= DASH_MAX_VAL) {
                    completedSum += value;
                    completedCount++;
                }
            }
        }

        const scoreDisplay = document.querySelector('#dash-score-display');
        const countDisplay = document.querySelector('#dash-completed-count');

        if (countDisplay) {
            countDisplay.textContent = `${completedCount}/${DASH_ITEMS_COUNT}`;
        }

        if (scoreDisplay) {
            if (completedCount >= DASH_MIN_REQUIRED) {
                const dashScore = (((completedSum / completedCount) - 1) * 25);
                // Securely write using textContent to prevent HTML injection (XSS)
                scoreDisplay.textContent = dashScore.toFixed(2);
                scoreDisplay.classList.remove('text-muted', 'text-danger');
                scoreDisplay.classList.add('text-success', 'fw-bold');
            } else {
                scoreDisplay.textContent = "Incomplete (needs ≥27 items)";
                scoreDisplay.classList.remove('text-success');
                scoreDisplay.classList.add('text-muted');
            }
        }
    }

    /**
     * Calculates the LEFS score.
     * Formula: Sum of all 20 columns. Max = 80.
     * Clinical standard requires all 20 items.
     */
    function calculateLEFS() {
        let completedSum = 0;
        let completedCount = 0;
        let isComplete = true;

        for (let i = 1; i <= LEFS_ITEMS_COUNT; i++) {
            let value = null;

            // 1. Try checked radio button: input[name="lefs_item_X"]:checked
            const checkedRadio = document.querySelector(`input[name="lefs_item_${i}"]:checked`);
            if (checkedRadio) {
                value = parseInt(checkedRadio.value, 10);
            } else {
                // 2. Fallback to select or number input: #lefs_item_X
                const textInput = document.querySelector(`#lefs_item_${i}`);
                if (textInput && textInput.value !== "") {
                    value = parseInt(textInput.value, 10);
                }
            }

            // Secure validation: check if value is integer and within valid bounds (0 - 4)
            if (value !== null && !isNaN(value) && Number.isInteger(value)) {
                if (value >= LEFS_MIN_VAL && value <= LEFS_MAX_VAL) {
                    completedSum += value;
                    completedCount++;
                } else {
                    isComplete = false;
                }
            } else {
                isComplete = false;
            }
        }

        const scoreDisplay = document.querySelector('#lefs-score-display');
        const countDisplay = document.querySelector('#lefs-completed-count');

        if (countDisplay) {
            countDisplay.textContent = `${completedCount}/${LEFS_ITEMS_COUNT}`;
        }

        if (scoreDisplay) {
            if (isComplete && completedCount === LEFS_ITEMS_COUNT) {
                scoreDisplay.textContent = `${completedSum} / 80`;
                scoreDisplay.classList.remove('text-muted', 'text-danger');
                scoreDisplay.classList.add('text-success', 'fw-bold');
            } else {
                scoreDisplay.textContent = "Incomplete (needs 20 items)";
                scoreDisplay.classList.remove('text-success');
                scoreDisplay.classList.add('text-muted');
            }
        }
    }

    // Attach Event Listeners to inputs once DOM is ready
    document.addEventListener('DOMContentLoaded', () => {
        // Event delegation to capture change events on questionnaire forms
        const dashForm = document.querySelector('#dash-score-form');
        if (dashForm) {
            dashForm.addEventListener('change', calculateDASH);
            dashForm.addEventListener('input', calculateDASH);
            // Run initial check
            calculateDASH();
        }

        const lefsForm = document.querySelector('#lefs-score-form');
        if (lefsForm) {
            lefsForm.addEventListener('change', calculateLEFS);
            lefsForm.addEventListener('input', calculateLEFS);
            // Run initial check
            calculateLEFS();
        }
    });

    // Expose functions to window in case external triggers are needed
    window.RegistryCalculators = {
        calculateDASH,
        calculateLEFS
    };
})();
