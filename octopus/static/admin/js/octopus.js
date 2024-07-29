function checkForwarded(initiator, target, checkText=false) {
  // checks if value of autocomplete field with forward is still available
  document.addEventListener("dal-init-function", function () {
    django.jQuery(initiator).on("change", function() {
      var $element = django.jQuery(target);

      var data = {forward: yl.getForwards($element), check_value: $element.val()}
      if (checkText) {
        data["check_text"] = $element.find("option:selected").text();
      }

      django.jQuery.ajax({
        url: $element.attr("data-autocomplete-light-url"),
        dataType: "json",
        data: data,
        beforeSend: function (xhr, settings) {
          xhr.setRequestHeader("X-CSRFToken", document.csrftoken);
        },
        success: function (data, textStatus, jqXHR) {
          if (!data.available) {
            $element.find("option").remove();
            $element.val(null).trigger("change");
          }
        }
      });
    });
  });
}


function mergeTabs(mainName, otherName) {
  var otherTab = $("#tablink-" + otherName);

  if (!otherTab.length) {
    return;
  }

  var mainContent = $("#tabcontent-" + mainName);
  var otherContent = $("#tabcontent-" + otherName);

  otherContent.children("div").appendTo(mainContent);
  otherContent.remove();
  otherTab.remove();
}


function toggleNewApplicationsDashboard() {
  $("#new_applications_dashboard > tbody").children("tr").slice(10).toggle();
}


function toggleNewRegistrationsDashboard() {
  $("#new_registrations_dashboard > tbody").children("tr").slice(10).toggle();
}


function toggleRecentConsentChangesDashboard() {
  $("#recent_consents_changes_dashboard > tbody").children("tr").slice(10).toggle();
}


// Django adds colons to labels, we don't want them
function hideLabelColons() {
  $("label").html(function() {
    return $(this).html().replace(/:/g, "");
  });
}


$(document).ready(function() {
  hideLabelColons();

  mergeTabs("komentare", "novy-komentar");
  mergeTabs("datovane-poznamky", "nova-datovana-poznamka");

  $(".full-history__check-filter").change(function() {
    if ($(this).is(":checked")) {
      $("tr.full-history__" + $(this).val()).show();
    }
    else {
      $("tr.full-history__" + $(this).val()).hide();
    }
  });


  if ($("#new_registrations_dashboard > tbody").children("tr").length > 10) {
    toggleNewRegistrationsDashboard();
  }
  else {
    $("#new_registrations_dashboard_switch").toggle();
  }

  $("#new_registrations_dashboard_switch").click(function(event) {
    event.preventDefault();
    toggleNewRegistrationsDashboard();
    $(this).toggle();
  });


  if ($("#new_applications_dashboard > tbody").children("tr").length > 10) {
    toggleNewApplicationsDashboard();
  }
  else {
    $("#new_applications_dashboard_switch").toggle();
  }

  $("#new_applications_dashboard_switch").click(function(event) {
    event.preventDefault();
    toggleNewApplicationsDashboard();
    $(this).toggle();
  });


  if ($("#recent_consents_changes_dashboard > tbody").children("tr").length > 10) {
    toggleRecentConsentChangesDashboard();
  }
  else {
    $("#recent_consents_changes_dashboard_switch").toggle();
  }

  $("#recent_consents_changes_dashboard_switch").click(function(event) {
    event.preventDefault();
    toggleRecentConsentChangesDashboard();
    $(this).toggle();
  });
});
