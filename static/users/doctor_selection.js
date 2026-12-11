const doctorSelection = document.getElementById("id_treating_doctor") || document.getElementById("id_assignment");
const visitDetails = document.getElementById("visit-details");
const tfVisitOption = document.getElementById("tf-visit-option");
const tfCheckbox = document.getElementById("id_tf_shift");

function showVisitDetailsForSelectedDoctor() {
    visitDetails.hidden = doctorSelection.required && doctorSelection.value === "";
    if (tfVisitOption && tfCheckbox) {
        const canSelectTf = doctorSelection.value === tfVisitOption.dataset.doctorId;
        tfVisitOption.hidden = !canSelectTf;
        tfCheckbox.disabled = !canSelectTf;
        if (!canSelectTf) {
            tfCheckbox.checked = false;
        }
    }
}

if (doctorSelection && visitDetails) {
    doctorSelection.addEventListener("change", showVisitDetailsForSelectedDoctor);
    showVisitDetailsForSelectedDoctor();
}
