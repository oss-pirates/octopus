$(document).ready(function() {
  // hiding manual person form fields when selected Person
  django.jQuery("#id_person").on("change", function(event) {
    if (event.target.value == "") {
      django.jQuery(".manual-person-data").removeClass("hidden");
    }
    else {
      django.jQuery(".manual-person-data").addClass("hidden");
    }
  });

  checkForwarded("#id_candidates_list", "#id_nominated_by");
});
