$(document).ready(function() {

  // Markdown help

  var showMdHelp = $("#show-md-help");
  var hideMdHelp = $("#hide-md-help");
  var mdHelp = $("#md-help");

  showMdHelp.click(function(event) {
    event.preventDefault();
    showMdHelp.addClass("hidden");
    hideMdHelp.removeClass("hidden");
    mdHelp.removeClass("hidden");
  });

  hideMdHelp.click(function(event) {
    event.preventDefault();
    showMdHelp.removeClass("hidden");
    hideMdHelp.addClass("hidden");
    mdHelp.addClass("hidden");
  });

  // contact address is same as permanent form magic

  var sameAddressCheckbox = $("#id_contact_address_is_same");
  var contactAddressFields = [
    $("#id_contact_address_name").parents(".form-field"),
    $("#id_contact_address_street").parents(".form-field"),
    $("#id_contact_address_city").parents(".form-field"),
    $("#id_contact_address_zip").parents(".form-field")
  ];

  function hideContactAddressFields() {
    contactAddressFields.forEach(function(item) {
      item.addClass("hidden");
    });
  }

  function showContactAddressFields() {
    contactAddressFields.forEach(function(item) {
      item.removeClass("hidden");
    });
  }

  sameAddressCheckbox.change(function(event) {
    if ($(this).is(":checked")) {
      hideContactAddressFields();
    } else {
      showContactAddressFields();
    }
  });

  // hide on page load if checked
  if (sameAddressCheckbox.is(":checked")) {
    hideContactAddressFields();
  }

  // past political membership details

  function showPoliticalMembershipDetails() {
    $("#id_past_political_membership_details").parents(".form-field").removeClass("hidden");
    $("#id_past_political_membership_details").attr("required", true);
  }

  function hidePoliticalMembershipDetails() {
    $("#id_past_political_membership_details").parents(".form-field").addClass("hidden");
    $("#id_past_political_membership_details").attr("required", false);
  }

  $("input[name=past_political_membership]").change(function(event) {
    if ($(this).val() == "ano") {
      showPoliticalMembershipDetails();
    }
    else {
      hidePoliticalMembershipDetails();
    }
  });

  // hide on load
  if ($("input[name=past_political_membership]:checked").val() != "ano") {
    hidePoliticalMembershipDetails();
  }

  // criminal record details

  function showCriminalRecordDetails() {
    $("#id_criminal_record_details").parents(".form-field").removeClass("hidden");
    $("#id_criminal_record_details").attr("required", true);
  }

  function hideCriminalRecordDetails() {
    $("#id_criminal_record_details").parents(".form-field").addClass("hidden");
    $("#id_criminal_record_details").attr("required", false);
  }

  $("input[name=criminal_record]").change(function(event) {
    if ($(this).val() == "ano") {
      showCriminalRecordDetails();
    }
    else {
      hideCriminalRecordDetails();
    }
  });

  // hide on load
  if ($("input[name=criminal_record]:checked").val() != "ano") {
    hideCriminalRecordDetails();
  }

  // registration form tweaks

  function setRegionRequirement() {
    if ($("#id_contact_by_koks").is(":checked")) {
      $("#id_home_team").prop("required", true);
      $("#id_home_team").closest(".form-field").addClass("form-field--required");
    }
    else {
      $("#id_home_team").prop("required", false);
      $("#id_home_team").closest(".form-field").removeClass("form-field--required");
    }
  }

  $("#id_contact_by_koks").change(function(event) {
    setRegionRequirement();
  });

  setRegionRequirement();

  var registrationOneTimeBlock = false;

  $("#registration-submit").click(function () {
    var block = false;

    if ($("#id_contact_by_koks").is(":checked") || $("#id_contact_for_donations").is(":checked")) {
      if (!$("#id_phone").val()) {
        $("#registration-missing-phone").removeClass("hidden");
        if (!registrationOneTimeBlock) {
          registrationOneTimeBlock = true;
          block = true;
        }
      }
    }
    else {
      $("#registration-missing-phone").addClass("hidden");
    }

    return !block;
  });
});
