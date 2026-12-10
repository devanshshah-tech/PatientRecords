const doctorSelection = document.getElementById("id_assignment");
const visitDetails = document.getElementById("visit-details");

function showVisitDetailsForSelectedDoctor() {
    visitDetails.hidden = doctorSelection.value === "";
}

if (doctorSelection && visitDetails) {
    doctorSelection.addEventListener("change", showVisitDetailsForSelectedDoctor);
    showVisitDetailsForSelectedDoctor();
}
