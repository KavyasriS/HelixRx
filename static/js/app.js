// PharmGuard Pro Terminal - Frontend Application
// Complete UI logic with backend integration

// ===========================
// State Management
// ===========================
const appState = {
    vcfFile: null,
    selectedDrugs: new Set(),
    selectedOtherMedications: new Set(),
    analysisData: null,
    patientId: null
};

// ===========================
// DOM Elements
// ===========================
const elements = {
    // File Upload
    dropzone: document.getElementById('dropzone'),
    vcfFileInput: document.getElementById('vcf-file-input'),
    vcfError: document.getElementById('vcf-error'),
    vcfSuccess: document.getElementById('vcf-success'),
    otherMedicationsSelectorBox: document.getElementById('other-medications-selector-box'),
    otherMedicationsSelected: document.getElementById('other-medications-selected'),
    otherMedicationsInput: document.getElementById('other-medications-input'),
    otherMedicationsDropdown: document.getElementById('other-medications-dropdown'),
    otherMedicationsOptions: document.getElementById('other-medications-options'),
    otherMedicationsClearAll: document.getElementById('other-medications-clear-all'),
    
    // Drug Selector
    drugSelectorBox: document.getElementById('drug-selector-box'),
    selectedDrugsContainer: document.getElementById('selected-drugs'),
    drugInput: document.getElementById('drug-input'),
    drugDropdown: document.getElementById('drug-dropdown'),
    drugOptions: document.querySelectorAll('.drug-option'),
    clearAll: document.getElementById('clear-all'),
    drugError: document.getElementById('drug-error'),
    
    // Analysis Button
    runButton: document.getElementById('run-analysis-btn'),
    
    // Results
    resultsContainer: document.getElementById('results-container'),
    resultsEmptyState: document.getElementById('results-empty-state'),
    resultsHeader: document.getElementById('results-header'),
    analysisDrugSelect: document.getElementById('analysis-drug-select'),
    downloadReportBtn: document.getElementById('download-report-btn'),
    genomicToggle: document.getElementById('toggle-genomic'),
    clinicalToggle: document.getElementById('toggle-clinical'),
    genomicView: document.getElementById('genomic-view'),
    clinicalView: document.getElementById('clinical-view'),
    clinicalRisk: document.getElementById('clinical-risk'),
    clinicalRiskDetail: document.getElementById('clinical-risk-detail'),
    clinicalUrgency: document.getElementById('clinical-urgency'),
    clinicalDosage: document.getElementById('clinical-dosage'),
    clinicalMonitoring: document.getElementById('clinical-monitoring'),
    riskStatus: document.getElementById('risk-status'),
    severityBadge: document.getElementById('severity-badge'),
    severityScore: document.getElementById('severity-score'),
    severityLevel: document.getElementById('severity-level'),
    gaugeArc: document.getElementById('gauge-arc'),
    detectedVariant: document.getElementById('detected-variant'),
    predictedPhenotype: document.getElementById('predicted-phenotype'),
    summaryPatient: document.getElementById('summary-patient'),
    summaryDrug: document.getElementById('summary-drug'),
    summaryGene: document.getElementById('summary-gene'),
    summaryPhenotype: document.getElementById('summary-phenotype'),
    summaryVariants: document.getElementById('summary-variants'),
    summaryEvidence: document.getElementById('summary-evidence'),
    phenoconversionCard: document.getElementById('phenoconversion-card'),
    phenoconversionSummary: document.getElementById('phenoconversion-summary'),
    phenoconversionDosage: document.getElementById('phenoconversion-dosage'),
    phenoconversionDosageText: document.getElementById('phenoconversion-dosage-text'),
    workflowSteps: document.querySelectorAll('[data-workflow-step]'),
    
    // Tabs
    tabButtons: document.querySelectorAll('.tab-button'),
    tabProfile: document.getElementById('tab-profile'),
    tabRecommendation: document.getElementById('tab-recommendation'),
    tabExplanation: document.getElementById('tab-explanation'),
    tabDietary: document.getElementById('tab-dietary'),
    metadataText: document.getElementById('metadata-text'),
    guidelineLink: document.getElementById('guideline-link'),
    recommendationContent: document.getElementById('recommendation-content'),
    explanationContent: document.getElementById('explanation-content'),
    dietaryContent: document.getElementById('dietary-content'),
    
    // Trust Badges
    cpicLevelBadge: document.getElementById('cpic-level-badge'),
    guidelineUpdated: document.getElementById('guideline-updated'),
    trustBadges: document.getElementById('trust-badges'),
    
    nutrigenomicSection: document.getElementById('nutrigenomic-section'),
    nutrigenomicContent: document.getElementById('nutrigenomic-content'),
    lifestyleGuidanceSection: document.getElementById('lifestyle-guidance-section'),
    lifestyleGuidanceContent: document.getElementById('lifestyle-guidance-content'),
    
    // Progress
    progressPercent: document.getElementById('progress-percent'),
    sessionId: document.getElementById('session-id')
};

// ===========================
// File Upload Logic
// ===========================
function initFileUpload() {
    // Click to browse
    elements.dropzone.addEventListener('click', (e) => {
        if (e.target.id !== 'vcf-file-input') {
            elements.vcfFileInput.click();
        }
    });
    
    // File input change
    elements.vcfFileInput.addEventListener('change', handleFileSelect);
    
    // Drag and drop
    elements.dropzone.addEventListener('dragover', (e) => {
        e.preventDefault();
        elements.dropzone.classList.add('border-blue-400', 'bg-blue-50');
    });
    
    elements.dropzone.addEventListener('dragleave', (e) => {
        e.preventDefault();
        elements.dropzone.classList.remove('border-blue-400', 'bg-blue-50');
    });
    
    elements.dropzone.addEventListener('drop', (e) => {
        e.preventDefault();
        elements.dropzone.classList.remove('border-blue-400', 'bg-blue-50');
        
        const files = e.dataTransfer.files;
        if (files.length > 0) {
            handleFile(files[0]);
        }
    });
}

function handleFileSelect(e) {
    const file = e.target.files[0];
    if (file) {
        handleFile(file);
    }
}

function handleFile(file) {
    // Reset errors
    elements.vcfError.classList.add('hidden');
    elements.vcfSuccess.classList.add('hidden');
    
    // Hide download report button when new file is selected
    if (elements.downloadReportBtn) {
        elements.downloadReportBtn.classList.add('hidden');
    }
    
    // Reset analysis data
    appState.analysisData = null;
    appState.patientId = null;
    
    // Validate file type
    if (!file.name.endsWith('.vcf')) {
        showVcfError();
        appState.vcfFile = null;
        return;
    }
    
    // Store file
    appState.vcfFile = file;
    updateWorkflow('drug');
    
    // Update UI
    showVcfSuccess(file.name);
}

function showVcfError() {
    elements.dropzone.classList.add('border-red-300', 'bg-red-50');
    elements.dropzone.classList.remove('border-gray-300', 'bg-gray-50');
    elements.vcfError.classList.remove('hidden');
}

function showVcfSuccess(filename) {
    elements.dropzone.classList.remove('border-red-300', 'bg-red-50', 'border-gray-300');
    elements.dropzone.classList.add('border-green-300', 'bg-green-50');
    elements.vcfSuccess.classList.remove('hidden');
    elements.vcfSuccess.innerHTML = `<i class="fa-solid fa-check-circle"></i> ${filename} loaded successfully`;
}

// ===========================
// Drug Selector Logic
// ===========================
function initDrugSelector() {
    const allDrugs = Array.from(elements.drugOptions).map(option => option.dataset.drug);

    // Open dropdown
    elements.drugSelectorBox.addEventListener('click', () => {
        elements.drugDropdown.classList.remove('hidden');
        elements.drugInput.focus();
    });
    
    // Close dropdown when clicking outside
    document.addEventListener('click', (e) => {
        if (!elements.drugSelectorBox.contains(e.target) && !elements.drugDropdown.contains(e.target)) {
            elements.drugDropdown.classList.add('hidden');
        }
    });
    
    // Drug option selection
    elements.drugOptions.forEach(option => {
        option.addEventListener('click', () => {
            const drug = option.dataset.drug;
            toggleDrug(drug);
            elements.drugInput.value = '';
            updateDropdownFilter(allDrugs, '');
        });
    });

    // Typing/filtering
    elements.drugInput.addEventListener('input', (e) => {
        const query = e.target.value.trim();
        elements.drugDropdown.classList.remove('hidden');
        updateDropdownFilter(allDrugs, query);
    });

    elements.drugInput.addEventListener('keydown', (e) => {
        if (e.key === 'Enter' || e.key === ',') {
            e.preventDefault();
            const typed = elements.drugInput.value.trim();
            if (!typed) {
                return;
            }
            const match = allDrugs.find(drug => drug.toLowerCase() === typed.toLowerCase());
            if (match) {
                toggleDrug(match);
                elements.drugInput.value = '';
                updateDropdownFilter(allDrugs, '');
            } else {
                const customDrug = typed.toUpperCase();
                toggleDrug(customDrug);
                elements.drugInput.value = '';
                updateDropdownFilter(allDrugs, '');
            }
        }
        if (e.key === 'Backspace' && !elements.drugInput.value) {
            const last = Array.from(appState.selectedDrugs).pop();
            if (last) {
                appState.selectedDrugs.delete(last);
                updateDrugDisplay();
            }
        }
    });
    
    // Clear all
    elements.clearAll.addEventListener('click', (e) => {
        e.stopPropagation();
        appState.selectedDrugs.clear();
        updateDrugDisplay();
    });
}

function toggleDrug(drug) {
    if (appState.selectedDrugs.has(drug)) {
        appState.selectedDrugs.delete(drug);
    } else {
        appState.selectedDrugs.add(drug);
    }
    updateDrugDisplay();
}

function updateDrugDisplay() {
    // Clear container but keep the input
    elements.selectedDrugsContainer.innerHTML = '';
    
    // Add drug tags
    if (appState.selectedDrugs.size === 0) {
        elements.clearAll.classList.add('hidden');
    } else {
        appState.selectedDrugs.forEach(drug => {
            const tag = createDrugTag(drug);
            elements.selectedDrugsContainer.appendChild(tag);
        });
        elements.clearAll.classList.remove('hidden');
    }

    elements.selectedDrugsContainer.appendChild(elements.drugInput);
    elements.drugInput.placeholder = appState.selectedDrugs.size === 0 ? 'Type drug name...' : '';
    
    // Hide error if drugs are selected
    if (appState.selectedDrugs.size > 0) {
        elements.drugError.classList.add('hidden');
        updateWorkflow('analyze');
    } else if (appState.vcfFile) {
        updateWorkflow('drug');
    }
}

function updateDropdownFilter(allDrugs, query) {
    const normalized = query.toLowerCase();
    elements.drugOptions.forEach(option => {
        const drug = option.dataset.drug;
        const matches = drug.toLowerCase().includes(normalized);
        option.classList.toggle('hidden', !matches);
    });
}

function createDrugTag(drug) {
    const tag = document.createElement('div');
    tag.className = 'bg-blue-100 text-blue-800 text-xs font-medium px-2.5 py-1 rounded flex items-center gap-1.5';
    tag.innerHTML = `
        <span>${drug}</span>
        <i class="fa-solid fa-xmark cursor-pointer hover:text-blue-900"></i>
    `;
    
    // Remove tag on click
    tag.querySelector('i').addEventListener('click', (e) => {
        e.stopPropagation();
        toggleDrug(drug);
    });
    
    return tag;
}

async function initOtherMedicationSelector() {
    let inhibitors = [];
    try {
        const response = await fetch('/api/inhibitors');
        if (!response.ok) {
            throw new Error(`Request failed with status ${response.status}`);
        }
        const data = await response.json();
        inhibitors = Array.isArray(data) ? data : [];
    } catch (error) {
        console.error('Could not load inhibitor options:', error);
    }

    inhibitors.forEach(({ drug, strength }) => {
        const option = document.createElement('li');
        option.className = 'drug-option text-gray-700 select-none relative py-2 pl-3 pr-9 hover:bg-gray-50 cursor-pointer';
        option.dataset.drug = drug;
        option.textContent = `${drug.charAt(0).toUpperCase() + drug.slice(1)} (${strength})`;
        elements.otherMedicationsOptions.appendChild(option);

        option.addEventListener('click', () => {
            toggleOtherMedication(drug);
            elements.otherMedicationsInput.value = '';
            updateOtherMedicationFilter('');
        });
    });

    elements.otherMedicationsSelectorBox.addEventListener('click', () => {
        elements.otherMedicationsDropdown.classList.remove('hidden');
        elements.otherMedicationsInput.focus();
    });

    document.addEventListener('click', (event) => {
        if (!elements.otherMedicationsSelectorBox.contains(event.target)
            && !elements.otherMedicationsDropdown.contains(event.target)) {
            elements.otherMedicationsDropdown.classList.add('hidden');
        }
    });

    elements.otherMedicationsInput.addEventListener('input', (event) => {
        elements.otherMedicationsDropdown.classList.remove('hidden');
        updateOtherMedicationFilter(event.target.value.trim());
    });

    elements.otherMedicationsInput.addEventListener('keydown', (event) => {
        if (event.key === 'Backspace' && !elements.otherMedicationsInput.value) {
            const last = Array.from(appState.selectedOtherMedications).pop();
            if (last) {
                toggleOtherMedication(last);
            }
        }
    });

    elements.otherMedicationsClearAll.addEventListener('click', (event) => {
        event.stopPropagation();
        appState.selectedOtherMedications.clear();
        updateOtherMedicationDisplay();
    });
}

function toggleOtherMedication(drug) {
    if (appState.selectedOtherMedications.has(drug)) {
        appState.selectedOtherMedications.delete(drug);
    } else {
        appState.selectedOtherMedications.add(drug);
    }
    updateOtherMedicationDisplay();
}

function updateOtherMedicationDisplay() {
    elements.otherMedicationsSelected.innerHTML = '';
    appState.selectedOtherMedications.forEach((drug) => {
        const tag = document.createElement('div');
        tag.className = 'bg-blue-100 text-blue-800 text-xs font-medium px-2.5 py-1 rounded flex items-center gap-1.5';

        const name = document.createElement('span');
        name.textContent = drug.charAt(0).toUpperCase() + drug.slice(1);
        const remove = document.createElement('i');
        remove.className = 'fa-solid fa-xmark cursor-pointer hover:text-blue-900';
        remove.addEventListener('click', (event) => {
            event.stopPropagation();
            toggleOtherMedication(drug);
        });

        tag.append(name, remove);
        elements.otherMedicationsSelected.appendChild(tag);
    });
    elements.otherMedicationsSelected.appendChild(elements.otherMedicationsInput);
    elements.otherMedicationsInput.placeholder = appState.selectedOtherMedications.size
        ? ''
        : 'Select other medicines (optional)';
    elements.otherMedicationsClearAll.classList.toggle(
        'hidden',
        appState.selectedOtherMedications.size === 0
    );
}

function updateOtherMedicationFilter(query) {
    const normalized = query.toLowerCase();
    elements.otherMedicationsOptions.querySelectorAll('.drug-option').forEach((option) => {
        const matches = option.dataset.drug.toLowerCase().includes(normalized)
            || option.textContent.toLowerCase().includes(normalized);
        option.classList.toggle('hidden', !matches);
    });
}

// ===========================
// Analysis Execution
// ===========================
function initAnalysis() {
    elements.runButton.addEventListener('click', async () => {
        // Validate inputs
        if (!validateInputs()) {
            return;
        }
        
        // Show loading state
        setLoadingState(true);
        
        try {
            // Prepare form data
            const formData = new FormData();
            formData.append('vcf_file', appState.vcfFile);
            formData.append('drugs', Array.from(appState.selectedDrugs).join(','));
            formData.append('other_medications', Array.from(appState.selectedOtherMedications).join(','));
            
            // Call API
            const response = await fetch('/api/analysis', {
                method: 'POST',
                body: formData
            });
            
            const data = await response.json();
            
            if (response.ok) {
                // Store analysis data
                appState.analysisData = data;
                
                // Display results
                displayResults(data);
                
                // Update progress
                updateProgress(100);
            } else {
                showError(data.error || 'Analysis failed');
            }
        } catch (error) {
            console.error('Analysis error:', error);
            showError('Network error. Please try again.');
        } finally {
            setLoadingState(false);
        }
    });
}

function validateInputs() {
    let isValid = true;
    
    // Check VCF file
    if (!appState.vcfFile) {
        showVcfError();
        isValid = false;
    }
    
    // Check drugs
    if (appState.selectedDrugs.size === 0) {
        elements.drugError.classList.remove('hidden');
        isValid = false;
    }
    
    return isValid;
}

function setLoadingState(loading) {
    if (loading) {
        updateWorkflow('analyze');
        elements.runButton.disabled = true;
        elements.runButton.innerHTML = `
            <i class="fa-solid fa-spinner fa-spin"></i>
            <span>ANALYZING...</span>
        `;
        elements.runButton.classList.add('opacity-75', 'cursor-not-allowed');
    } else {
        elements.runButton.disabled = false;
        elements.runButton.innerHTML = `
            <i class="fa-regular fa-circle-play"></i>
            <span>RUN GENOMIC ANALYSIS</span>
        `;
        elements.runButton.classList.remove('opacity-75', 'cursor-not-allowed');
    }
}

function updateProgress(percent) {
    elements.progressPercent.textContent = `${percent}%`;
}

function updateWorkflow(currentStep) {
    const order = ['upload', 'drug', 'analyze', 'results'];
    const currentIndex = order.indexOf(currentStep);
    elements.workflowSteps.forEach(step => {
        const stepIndex = order.indexOf(step.dataset.workflowStep);
        step.classList.toggle('is-current', stepIndex === currentIndex);
        step.classList.toggle('is-complete', stepIndex < currentIndex);
    });
}

function showError(message) {
    alert(`Error: ${message}`);
}

// ===========================
// Results Display
// ===========================
function displayResults(data) {
    // Show results container
    elements.resultsContainer.classList.remove('hidden');
    elements.resultsEmptyState.classList.add('hidden');
    elements.resultsHeader.classList.remove('hidden');
    elements.genomicView.classList.remove('hidden');
    updateWorkflow('results');
    
    // Show download report button
    if (elements.downloadReportBtn) {
        elements.downloadReportBtn.classList.remove('hidden');
    }
    
    // Store patient ID for report generation
    if (data.analyses && data.analyses.length > 0 && data.analyses[0].patient_id) {
        appState.patientId = data.analyses[0].patient_id;
    }
    
    // Scroll to results
    elements.resultsContainer.scrollIntoView({ behavior: 'smooth', block: 'nearest' });
    
    // Display first analysis (if multiple drugs)
    if (data.analyses && data.analyses.length > 0) {
        initDrugResultsSelector(data.analyses);
        displayAnalysis(data.analyses[0]);
    }

    displayNutrigenomicProfile(data.nutrigenomic_profile);
    
}

function displayNutrigenomicProfile(profile) {
    if (!elements.nutrigenomicSection || !elements.nutrigenomicContent) {
        return;
    }

    elements.nutrigenomicSection.classList.remove('hidden');
    const entries = (Array.isArray(profile) ? profile : []).filter(entry =>
        typeof entry.recommendation === 'string' && entry.recommendation.trim()
        || typeof entry.avoid === 'string' && entry.avoid.trim()
    );

    if (entries.length === 0) {
        elements.nutrigenomicContent.innerHTML = `
            <div class="nutrition-empty-state">
                <div class="nutrition-empty-icon"><i class="fa-solid fa-leaf"></i></div>
                <h4>No nutrition-specific genetic findings available</h4>
                <p>Nutrition recommendations will appear here when supported by the available genetic profile.</p>
            </div>
        `;
        return;
    }

    elements.nutrigenomicContent.innerHTML = entries.map(entry => {
        const recommendation = typeof entry.recommendation === 'string' && entry.recommendation.trim();
        const caution = typeof entry.avoid === 'string' && entry.avoid.trim();
        const guidance = recommendation || caution;
        const isCaution = !recommendation && caution;
        return `
            <article class="nutrition-card ${isCaution ? 'nutrition-card-caution' : ''}">
                <div class="nutrition-card-label">
                    <i class="fa-solid ${isCaution ? 'fa-triangle-exclamation' : 'fa-bowl-food'}"></i>
                    <span>${isCaution ? 'Dietary consideration' : 'Recommended'}</span>
                </div>
                <p class="nutrition-guidance">${guidance}</p>
                ${entry.gene ? `<p class="nutrition-basis"><i class="fa-solid fa-dna"></i> Genetic basis: ${entry.gene}${entry.phenotype ? ` - ${entry.phenotype}` : ''}</p>` : ''}
            </article>
        `;
    }).join('');
}

function displayAnalysis(analysis) {
    // Risk Assessment
    const risk = analysis.risk_assessment;
    const riskLabel = risk.risk_label || 'UNKNOWN';
    const severity = normalizeSeverity(risk.severity, riskLabel);
    const confidence = Number.parseFloat(risk.confidence_score);
    const safeSeverity = Number.isFinite(severity) ? severity : 0;
    const safeConfidence = Number.isFinite(confidence) ? confidence : 0;
    const displaySeverityScore = Number.isFinite(safeConfidence) ? safeConfidence * 10 : safeSeverity;
    
    // Update risk status
    elements.riskStatus.textContent = riskLabel;
    elements.riskStatus.className = getRiskClass(riskLabel);
    
    // Update severity
    elements.severityScore.textContent = displaySeverityScore.toFixed(1);
    const severityText = getSeverityText(safeSeverity, risk.severity);
    elements.severityLevel.textContent = `(${severityText})`;
    
    // Update badge colors
    const { bgColor, textColor } = getSeverityColors(riskLabel);
    elements.severityBadge.className = `${bgColor} rounded-md px-3 py-2 inline-flex items-center`;
    elements.severityScore.className = `text-xl font-bold ${textColor} mr-2`;
    elements.severityLevel.className = `text-sm font-bold ${textColor}`;
    
    // Update gauge
    updateGauge(safeConfidence, riskLabel, safeSeverity);
    
    // Update variant info
    const profile = analysis.pharmacogenomic_profile || {};
    const primaryGene = profile.primary_gene || 'N/A';
    const diplotype = profile.diplotype || 'N/A';
    const variantCount = Array.isArray(profile.detected_variants) ? profile.detected_variants.length : 0;
    elements.detectedVariant.textContent = `${primaryGene}: ${diplotype} (${variantCount} variants)`;
    
    // Display phenotype with helpful context
    const phenotype = profile.phenotype || 'UNKNOWN';
    if (phenotype === 'No variants detected' || variantCount === 0) {
        elements.predictedPhenotype.textContent = 'No variants detected in VCF';
        elements.predictedPhenotype.title = 'This gene has no pharmacogenomic variants in the uploaded VCF file';
    } else {
        elements.predictedPhenotype.textContent = phenotype;
        elements.predictedPhenotype.title = '';
    }

    elements.summaryPatient.textContent = analysis.patient_id || 'Not provided';
    elements.summaryDrug.textContent = analysis.drug || 'Not provided';
    elements.summaryGene.textContent = primaryGene;
    elements.summaryPhenotype.textContent = phenotype;
    elements.summaryVariants.textContent = String(variantCount);
    elements.summaryEvidence.textContent = analysis.cpic_evidence_level
        ? `CPIC Level ${analysis.cpic_evidence_level}`
        : 'Not provided';

    updatePhenoconversion(analysis);
    
    // Update tabs
    updateTabs(analysis);

    // Update clinical view summary
    updateClinicalView(analysis);
    displayLifestyleGuidance(analysis.lifestyle_guidance);
}

function displayLifestyleGuidance(guidance) {
    elements.lifestyleGuidanceContent.replaceChildren();
    if (
        !guidance
        || !Array.isArray(guidance.suggestions)
        || typeof guidance.note !== 'string'
    ) {
        elements.lifestyleGuidanceSection.classList.add('hidden');
        return;
    }

    guidance.suggestions.forEach((suggestion) => {
        if (
            !suggestion
            || typeof suggestion.activity !== 'string'
            || typeof suggestion.reason !== 'string'
        ) {
            return;
        }

        const card = document.createElement('article');
        card.className = 'nutrition-card';
        const label = document.createElement('div');
        label.className = 'nutrition-card-label';
        label.textContent = 'General wellness suggestion';
        const activity = document.createElement('p');
        activity.className = 'nutrition-guidance';
        activity.textContent = suggestion.activity;
        const reason = document.createElement('p');
        reason.className = 'nutrition-basis';
        reason.textContent = suggestion.reason;
        card.append(label, activity, reason);
        elements.lifestyleGuidanceContent.appendChild(card);
    });

    const note = document.createElement('p');
    note.className = 'nutrition-basis';
    note.textContent = guidance.note;
    elements.lifestyleGuidanceContent.appendChild(note);
    elements.lifestyleGuidanceSection.classList.toggle(
        'hidden',
        elements.lifestyleGuidanceContent.childElementCount === 1
    );
}

function updatePhenoconversion(analysis) {
    const profile = analysis.pharmacogenomic_profile || {};
    const phenoconversion = profile.phenoconversion || {};
    const hasOtherMedications = appState.selectedOtherMedications.size > 0;

    if (!hasOtherMedications) {
        elements.phenoconversionCard.classList.add('hidden');
        elements.phenoconversionDosage.classList.add('hidden');
        return;
    }

    if (phenoconversion.converted) {
        const inhibitors = Array.isArray(phenoconversion.inhibitors)
            ? phenoconversion.inhibitors
                .map(inhibitor => inhibitor.drug)
                .filter(Boolean)
                .map(drug => drug.charAt(0).toUpperCase() + drug.slice(1))
            : [];
        const inhibitorNames = inhibitors.join(', ') || 'an inhibitor';
        const genotypePhenotype = phenoconversion.genotype_phenotype || profile.phenotype || 'Unknown';
        const effectivePhenotype = phenoconversion.effective_phenotype || 'Unknown';

        elements.phenoconversionCard.classList.add('nutrition-card-caution');
        elements.phenoconversionSummary.textContent =
            `Genotype: ${genotypePhenotype} → Effective: ${effectivePhenotype} (due to ${inhibitorNames})`;
    } else {
        elements.phenoconversionCard.classList.remove('nutrition-card-caution');
        elements.phenoconversionSummary.textContent = 'No interacting medicines';
    }

    const dosageAdjustment = analysis.clinical_recommendation?.dosage_adjustment;
    elements.phenoconversionDosageText.textContent =
        typeof dosageAdjustment === 'string' && dosageAdjustment.trim()
            ? dosageAdjustment
            : 'No CPIC recommendation available';
    elements.phenoconversionCard.classList.remove('hidden');
    elements.phenoconversionDosage.classList.remove('hidden');
}

function updateClinicalView(analysis) {
    const risk = analysis.risk_assessment || {};
    const recommendation = analysis.clinical_recommendation || {};

    const riskLabel = risk.risk_label || 'Unknown';
    const severityText = getSeverityText(normalizeSeverity(risk.severity, riskLabel), risk.severity);

    elements.clinicalRisk.textContent = riskLabel;
    elements.clinicalRiskDetail.textContent = `Severity: ${severityText}`;
    elements.clinicalUrgency.textContent = getDisplayedUrgency(recommendation).toUpperCase();
    elements.clinicalDosage.textContent = recommendation.dosage_adjustment || 'Not available';
    elements.clinicalMonitoring.textContent = recommendation.monitoring || 'Not available';
}

function getRiskClass(riskLabel) {
    const riskUpper = riskLabel.toUpperCase();
    if (riskUpper.includes('NO VARIANTS') || riskUpper.includes('UNABLE TO')) {
        return 'text-6xl font-bold text-gray-400 tracking-tight';
    } else if (riskUpper.includes('SAFE') || riskUpper.includes('NORMAL')) {
        return 'text-6xl font-bold text-green-500 tracking-tight';
    } else if (riskUpper.includes('MODERATE') || riskUpper.includes('CAUTION')) {
        return 'text-6xl font-bold text-yellow-500 tracking-tight';
    } else if (riskUpper.includes('HIGH') || riskUpper.includes('CRITICAL') || riskUpper.includes('TOXIC')) {
        return 'text-6xl font-bold text-red-500 tracking-tight';
    }
    return 'text-6xl font-bold text-gray-500 tracking-tight';
}

function getSeverityText(severity, rawSeverity) {
    if (typeof rawSeverity === 'string' && rawSeverity.trim()) {
        return rawSeverity.trim().toUpperCase();
    }
    if (severity < 1) return 'NONE';
    if (severity < 3) return 'LOW';
    if (severity < 6) return 'MODERATE';
    if (severity < 8) return 'HIGH';
    return 'CRITICAL';
}

function getSeverityColors(riskLabel) {
    const riskUpper = riskLabel.toUpperCase();
    if (riskUpper.includes('NO VARIANTS') || riskUpper.includes('UNABLE TO')) {
        return {
            bgColor: 'bg-gray-200',
            textColor: 'text-gray-600'
        };
    } else if (riskUpper.includes('SAFE') || riskUpper.includes('NORMAL')) {
        return {
            bgColor: 'bg-green-100',
            textColor: 'text-green-800'
        };
    } else if (riskUpper.includes('MODERATE') || riskUpper.includes('CAUTION')) {
        return {
            bgColor: 'bg-yellow-100',
            textColor: 'text-yellow-800'
        };
    } else if (riskUpper.includes('HIGH') || riskUpper.includes('CRITICAL') || riskUpper.includes('TOXIC')) {
        return {
            bgColor: 'bg-red-100',
            textColor: 'text-red-800'
        };
    }
    return {
        bgColor: 'bg-gray-100',
        textColor: 'text-gray-800'
    };
}

function updateGauge(confidence, riskLabel, severity = 0) {
    const percentage = Math.round(confidence * 100);
    const circumference = 157; // Approximate arc length
    const offset = circumference - (circumference * confidence);
    
    // Update stroke offset
    elements.gaugeArc.style.strokeDashoffset = offset;
    
    // Update color based on severity score (0-10 scale)
    // Maps: 0-2 = green (safe), 3-6 = yellow (caution), 7-10 = red (risk)
    // Special case: if "No variants detected", use gray/muted
    const riskUpper = riskLabel.toUpperCase();
    let color = '#22c55e'; // green (safe)
    if (riskUpper.includes('NO VARIANTS') || riskUpper.includes('UNABLE TO')) {
        color = '#9ca3af'; // gray - no data available
    } else if (severity <= 2) {
        color = '#22c55e'; // Green - Safe
    } else if (severity <= 6) {
        color = '#eab308'; // Yellow - Moderate risk
    } else {
        color = '#ef4444'; // Red - High/Critical risk
    }
    elements.gaugeArc.setAttribute('stroke', color);
}

function updateTabs(analysis) {
    const profile = analysis.pharmacogenomic_profile || {};
    const recommendation = analysis.clinical_recommendation;
    const explanation = analysis.llm_generated_explanation;
    const guidelineUrl = analysis.guideline_url;
    const cpicLevel = analysis.cpic_evidence_level || 'N/A';
    
    // Profile tab
    elements.metadataText.textContent = `${analysis.drug || 'N/A'} - ${profile.primary_gene || 'N/A'} (${profile.diplotype || 'N/A'})`;
    
    // Update CPIC Evidence Level Badge
    if (elements.cpicLevelBadge && cpicLevel !== 'N/A') {
        elements.cpicLevelBadge.textContent = `CPIC Level ${cpicLevel}`;
        
        // Color code based on level
        const badgeParent = elements.cpicLevelBadge.parentElement;
        if (cpicLevel === 'A') {
            badgeParent.className = 'inline-flex items-center gap-1 px-2 py-1 bg-green-100 text-green-800 text-xs font-semibold rounded';
        } else if (cpicLevel === 'B') {
            badgeParent.className = 'inline-flex items-center gap-1 px-2 py-1 bg-blue-100 text-blue-800 text-xs font-semibold rounded';
        } else if (cpicLevel === 'C' || cpicLevel === 'D') {
            badgeParent.className = 'inline-flex items-center gap-1 px-2 py-1 bg-yellow-100 text-yellow-800 text-xs font-semibold rounded';
        }
    }
    
    // Update guideline last updated (use timestamp from analysis or default)
    if (elements.guidelineUpdated && analysis.timestamp) {
        const date = new Date(analysis.timestamp);
        const monthYear = date.toLocaleDateString('en-US', { month: 'short', year: 'numeric' });
        elements.guidelineUpdated.textContent = `Updated: ${monthYear}`;
    }
    
    if (guidelineUrl) {
        elements.guidelineLink.href = guidelineUrl;
        elements.guidelineLink.textContent = guidelineUrl;
        elements.guidelineLink.style.display = 'inline';
    } else {
        elements.guidelineLink.style.display = 'none';
    }
    
    // Recommendation tab
    elements.recommendationContent.innerHTML = formatClinicalRecommendation(recommendation, analysis);
    
    // Explanation tab
    elements.explanationContent.innerHTML = formatClinicalExplanation(explanation);

    // Dietary precautions tab
    elements.dietaryContent.innerHTML = formatDietaryPrecautions(analysis.dietary_precautions);
}

function normalizeSeverity(severity, riskLabel) {
    if (typeof severity === 'number') {
        return severity;
    }
    if (typeof severity === 'string') {
        const numeric = Number.parseFloat(severity);
        if (Number.isFinite(numeric)) {
            return numeric;
        }
        const severityMap = {
            none: 0,
            low: 2,
            moderate: 5,
            high: 7,
            critical: 9
        };
        const mapped = severityMap[severity.toLowerCase()];
        if (Number.isFinite(mapped)) {
            return mapped;
        }
    }
    const labelMap = {
        safe: 0,
        normal: 0,
        'adjust dosage': 5,
        toxic: 9,
        ineffective: 7,
        unknown: 2
    };
    if (typeof riskLabel === 'string') {
        const normalized = riskLabel.toLowerCase();
        if (labelMap[normalized] !== undefined) {
            return labelMap[normalized];
        }
    }
    return 0;
}

function initDrugResultsSelector(analyses) {
    const select = elements.analysisDrugSelect;
    if (!select) {
        return;
    }

    select.innerHTML = '';
    analyses.forEach((analysis, index) => {
        const option = document.createElement('option');
        option.value = analysis.drug || `analysis-${index + 1}`;
        option.textContent = analysis.drug || `Analysis ${index + 1}`;
        select.appendChild(option);
    });

    select.classList.remove('hidden');
    select.onchange = () => {
        const selected = analyses.find(analysis => analysis.drug === select.value) || analyses[0];
        displayAnalysis(selected);
    };
}

function formatClinicalRecommendation(recommendation, analysis = {}) {
    if (!recommendation || typeof recommendation !== 'object') {
        return `<p>${recommendation || 'No recommendation available'}</p>`;
    }

    const profile = analysis.pharmacogenomic_profile || {};
    const phenoconversion = profile.phenoconversion || {};
    const isCyp2d6OpioidConversion = phenoconversion.converted
        && (profile.primary_gene || '').toUpperCase() === 'CYP2D6'
        && ['CODEINE', 'TRAMADOL'].includes((analysis.drug || '').toUpperCase());
    const inhibitorNames = Array.isArray(phenoconversion.inhibitors)
        ? phenoconversion.inhibitors
            .map(inhibitor => inhibitor.drug)
            .filter(Boolean)
            .map(drug => drug.charAt(0).toUpperCase() + drug.slice(1))
        : [];
    const effectivePhenotype = phenoconversion.effective_phenotype || profile.phenotype || 'unknown';
    const selectedDrug = (analysis.drug || 'the drug').toLowerCase();
    const patientSpecificReason = isCyp2d6OpioidConversion
        ? `Your effective phenotype is ${effectivePhenotype} due to ${inhibitorNames.join(', ') || 'an inhibitor'}, so ${selectedDrug} ${effectivePhenotype.toUpperCase() === 'PM' ? 'cannot be activated' : 'activation may be reduced'}.`
        : null;
    const alternatives = Array.isArray(recommendation.alternative_drugs)
        ? recommendation.alternative_drugs
        : [];

    // Format alternatives - handle both simple strings and structured objects with reasoning
    let alternativesHtml = '';
    if (alternatives.length > 0) {
        if (alternatives[0].drug_name) {
            // Structured alternatives with reasoning
            alternativesHtml = alternatives.map(alt => `
                <div class="alternative-drug-item">
                    <strong>${alt.drug_name}</strong>
                    <p><em>Why recommended:</em> ${alt.reason || 'See details below'}</p>
                    <p><em>Suitable for you because:</em> ${patientSpecificReason || alt.why_suitable || alt.reason || 'Alternative option'}</p>
                </div>
            `).join('');
        } else {
            // Simple list of drug names
            alternativesHtml = alternatives.join(', ');
        }
    }

    return `
        <div class="space-y-2">
            <p><strong>Dosage adjustment:</strong> ${recommendation.dosage_adjustment || 'Not available'}</p>
            <p><strong>Monitoring:</strong> ${recommendation.monitoring || 'Not available'}</p>
            <div>
                <strong>Alternative drugs:</strong>
                ${alternatives.length ? `<div class="alternatives-container">${alternativesHtml}</div>` : '<span>None listed</span>'}
            </div>
            <p><strong>Urgency:</strong> <span class="urgency-badge urgency-${getDisplayedUrgency(recommendation).toLowerCase().replace(/\s+/g, '-')}">${getDisplayedUrgency(recommendation)}</span></p>
        </div>
    `;
}

function getDisplayedUrgency(recommendation) {
    const urgency = (recommendation.urgency || 'routine').toString();
    const dosageAdjustment = recommendation.dosage_adjustment || '';
    if (urgency.toLowerCase() === 'routine' && /\bavoid\b/i.test(dosageAdjustment)) {
        return 'review before prescribing';
    }
    return urgency;
}

function formatClinicalExplanation(explanation) {
    if (!explanation || typeof explanation !== 'object') {
        return `<p>${explanation || 'No explanation available'}</p>`;
    }

    const notes = Array.isArray(explanation.interaction_notes)
        ? explanation.interaction_notes
        : [];

    return `
        <div class="space-y-2">
            <p><strong>Summary:</strong> ${explanation.summary || 'Not available'}</p>
            <p><strong>Mechanism:</strong> ${explanation.mechanism || 'Not available'}</p>
            <p><strong>Interaction notes:</strong> ${notes.length ? notes.join(' • ') : 'None listed'}</p>
            <p><strong>Evidence basis:</strong> ${explanation.evidence_basis || 'Not available'}</p>
        </div>
    `;
}

function formatDietaryPrecautions(precautions) {
    if (!Array.isArray(precautions) || precautions.length === 0) {
        return '<p>No known food interactions for this drug.</p>';
    }

    const severityClasses = {
        low: 'bg-green-100 text-green-800',
        moderate: 'bg-orange-100 text-orange-800',
        high: 'bg-red-100 text-red-800'
    };

    return precautions.map(precaution => {
        const severity = (precaution.severity || 'low').toLowerCase();
        const badgeClass = severityClasses[severity] || severityClasses.low;
        return `
            <div class="border border-gray-200 rounded-md p-3 space-y-1">
                <div class="flex flex-wrap items-center gap-2">
                    <strong>${precaution.food || 'Unknown food or supplement'}</strong>
                    <span class="${badgeClass} px-2 py-1 rounded text-xs font-semibold uppercase">${severity}</span>
                </div>
                <p><strong>Effect:</strong> ${precaution.effect || 'Not available'}</p>
                <p><strong>Advice:</strong> ${precaution.advice || 'Discuss with your healthcare provider.'}</p>
            </div>
        `;
    }).join('');
}

// ===========================
// Tab Navigation
// ===========================
function initTabs() {
    elements.tabButtons.forEach(button => {
        button.addEventListener('click', () => {
            const tabName = button.dataset.tab;
            switchTab(tabName);
        });
    });
}

function switchTab(tabName) {
    // Update button styles
    elements.tabButtons.forEach(btn => {
        if (btn.dataset.tab === tabName) {
            btn.className = 'tab-button border-b-2 border-blue-600 py-2 px-1 text-sm font-medium text-blue-600';
        } else {
            btn.className = 'tab-button border-b-2 border-transparent py-2 px-1 text-sm font-medium text-gray-500 hover:text-gray-700 hover:border-gray-300';
        }
    });
    
    // Show/hide content
    const tabs = ['profile', 'recommendation', 'explanation', 'dietary'];
    tabs.forEach(tab => {
        const content = document.getElementById(`tab-${tab}`);
        if (tab === tabName) {
            content.classList.remove('hidden');
        } else {
            content.classList.add('hidden');
        }
    });
}

function initReportDownload() {
    // Download Report
    if (elements.downloadReportBtn) {
        elements.downloadReportBtn.addEventListener('click', () => {
            downloadReport();
        });
    }
}

function showToast(message) {
    // Simple toast notification (you can enhance this)
    const toast = document.createElement('div');
    toast.className = 'fixed bottom-4 right-4 bg-gray-800 text-white px-4 py-2 rounded shadow-lg text-sm z-50';
    toast.textContent = message;
    document.body.appendChild(toast);
    
    setTimeout(() => {
        toast.remove();
    }, 2000);
}

// ===========================
// Session Info
// ===========================
function initSession() {
    // Generate random session ID
    const sessionId = `${Math.floor(1000 + Math.random() * 9000)}-BETA`;
    elements.sessionId.textContent = sessionId;
}

// ===========================
// Initialize App
// ===========================
document.addEventListener('DOMContentLoaded', () => {
    initSession();
    initFileUpload();
    initDrugSelector();
    initOtherMedicationSelector();
    initAnalysis();
    initTabs();
    initReportDownload();
    initViewToggle();
    
    console.log('PharmGuard Pro Terminal initialized');
});

function initViewToggle() {
    if (!elements.genomicToggle || !elements.clinicalToggle) {
        return;
    }

    elements.genomicToggle.addEventListener('click', () => {
        setViewMode('genomic');
    });

    elements.clinicalToggle.addEventListener('click', () => {
        setViewMode('clinical');
    });
}

function setViewMode(mode) {
    const isGenomic = mode === 'genomic';
    elements.genomicView.classList.toggle('hidden', !isGenomic);
    elements.clinicalView.classList.toggle('hidden', isGenomic);

    elements.genomicToggle.className = isGenomic
        ? 'bg-white shadow-sm px-3 py-1 rounded text-xs font-bold text-gray-800 uppercase tracking-wide'
        : 'px-3 py-1 rounded text-xs font-medium text-gray-500 hover:text-gray-700 uppercase tracking-wide';

    elements.clinicalToggle.className = !isGenomic
        ? 'bg-white shadow-sm px-3 py-1 rounded text-xs font-bold text-gray-800 uppercase tracking-wide'
        : 'px-3 py-1 rounded text-xs font-medium text-gray-500 hover:text-gray-700 uppercase tracking-wide';
}

async function downloadReport() {
    if (!appState.analysisData || !appState.analysisData.analyses || appState.analysisData.analyses.length === 0) {
        showToast('No analysis data available');
        return;
    }
    
    try {
        // Show loading state
        const btn = elements.downloadReportBtn;
        const originalText = btn.innerHTML;
        btn.innerHTML = '<i class="fa-solid fa-spinner fa-spin"></i> <span>GENERATING...</span>';
        btn.disabled = true;
        
        // Get patient ID from first analysis or use default
        const patientId = appState.patientId || 'PATIENT_UNKNOWN';
        
        // Send request to generate report
        const response = await fetch('/generate-report', {
            method: 'POST',
            headers: {
                'Content-Type': 'application/json'
            },
            body: JSON.stringify({
                analyses: appState.analysisData.analyses,
                patient_id: patientId
            })
        });
        
        if (!response.ok) {
            throw new Error('Failed to generate report');
        }
        
        // Get the HTML report
        const reportHtml = await response.text();
        
        // Create blob and download
        const blob = new Blob([reportHtml], { type: 'text/html' });
        const url = URL.createObjectURL(blob);
        const a = document.createElement('a');
        a.href = url;
        a.download = `pharmguard-report-${patientId}-${Date.now()}.html`;
        a.click();
        URL.revokeObjectURL(url);
        
        // Restore button state
        btn.innerHTML = originalText;
        btn.disabled = false;
        
        showToast('Report downloaded successfully');
    } catch (error) {
        console.error('Error downloading report:', error);
        showToast('Failed to download report');
        const btn = elements.downloadReportBtn;
        btn.innerHTML = '<i class="fa-solid fa-download"></i> <span>DOWNLOAD REPORT</span>';
        btn.disabled = false;
    }
}
