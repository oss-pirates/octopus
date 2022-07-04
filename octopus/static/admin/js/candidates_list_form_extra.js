$(document).ready(function() {
  // set candidates nums for certain candidates list types
  django.jQuery("#id_election").on("change", function(event) {
    var name = django.jQuery(this).find("option:selected").text();
    var electedNum = django.jQuery("#id_elected_num");
    var substitutesNum = django.jQuery("#id_substitutes_num");
    var extendedHeadNum = django.jQuery("#id_extended_head_num");
    var manualFields = django.jQuery(".manual-candidates-nums");

    if (name.startsWith("Senát") || name.startsWith("Prezident")) {
      electedNum.val(1);
      substitutesNum.val(0);
      extendedHeadNum.val(null);
      manualFields.addClass("hidden");
    }
    else {
      manualFields.removeClass("hidden");
    }
  });

  // hiding manual agent form fields when selected Person
  django.jQuery("#id_agent").on("change", function(event) {
    if (event.target.value == "") {
      django.jQuery(".field-agent_first_name").removeClass("hidden");
      django.jQuery(".field-agent_last_name").removeClass("hidden");
      django.jQuery(".field-agent_address").removeClass("hidden");
      django.jQuery(".field-agent_email").removeClass("hidden");
      django.jQuery(".field-agent_phone").removeClass("hidden");
      django.jQuery(".field-agent_databox_id").removeClass("hidden");
    }
    else {
      django.jQuery(".field-agent_first_name").addClass("hidden");
      django.jQuery(".field-agent_last_name").addClass("hidden");
      django.jQuery(".field-agent_address").addClass("hidden");
      django.jQuery(".field-agent_email").addClass("hidden");
      django.jQuery(".field-agent_phone").addClass("hidden");
      django.jQuery(".field-agent_databox_id").addClass("hidden");
    }
  });

  django.jQuery("#id_agent_substitute").on("change", function(event) {
    if (event.target.value == "") {
      django.jQuery(".field-agent_substitute_first_name").removeClass("hidden");
      django.jQuery(".field-agent_substitute_last_name").removeClass("hidden");
      django.jQuery(".field-agent_substitute_address").removeClass("hidden");
      django.jQuery(".field-agent_substitute_email").removeClass("hidden");
      django.jQuery(".field-agent_substitute_phone").removeClass("hidden");
      django.jQuery(".field-agent_substitute_databox_id").removeClass("hidden");
    }
    else {
      django.jQuery(".field-agent_substitute_first_name").addClass("hidden");
      django.jQuery(".field-agent_substitute_last_name").addClass("hidden");
      django.jQuery(".field-agent_substitute_address").addClass("hidden");
      django.jQuery(".field-agent_substitute_email").addClass("hidden");
      django.jQuery(".field-agent_substitute_phone").addClass("hidden");
      django.jQuery(".field-agent_substitute_databox_id").addClass("hidden");
    }
  });
});
