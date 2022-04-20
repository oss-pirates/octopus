$(document).ready(function() {
  // hiding manual person form fields when selected Person
  document.getElementById("id_person").onchange = function(event) {
    var manualFields = document.getElementsByClassName("manual-person-data");
    for (var i = 0; i < manualFields.length; i++) {
      if (event.target.value == "") {
        manualFields[i].classList.remove("hidden");
      }
      else {
        manualFields[i].classList.add("hidden");
      }
    }
  };

  checkForwarded("#id_candidates_list", "#id_nominated_by");
});
