from eppy.modeleditor import IDF
import os
from collections import defaultdict

def parse_internal_loads(baseline_idf, template_idf):
    # Get the zone name from the baseline IDF
    baseline_zone = baseline_idf.idfobjects['ZONE'][0].Name

    # Parse Lights
    for light in template_idf.idfobjects['LIGHTS']:
        new_light = baseline_idf.copyidfobject(light)
        new_light.Zone_or_ZoneList_or_Space_or_SpaceList_Name = baseline_zone

    # Parse People
    for person in template_idf.idfobjects['PEOPLE']:
        new_person = baseline_idf.copyidfobject(person)
        new_person.Zone_or_ZoneList_or_Space_or_SpaceList_Name = baseline_zone

    # Parse Electric Equipment
    for equip in template_idf.idfobjects['ELECTRICEQUIPMENT']:
        new_equip = baseline_idf.copyidfobject(equip)
        new_equip.Zone_or_ZoneList_or_Space_or_SpaceList_Name = baseline_zone

    return baseline_idf

def parse_schedules(baseline_idf, template_idf):
    schedule_types = [
        'SCHEDULE:YEAR',
        'SCHEDULE:WEEK:DAILY',
        'SCHEDULE:WEEK:COMPACT',
        'SCHEDULE:DAY:HOURLY',
        'SCHEDULE:DAY:INTERVAL',
        'SCHEDULE:DAY:LIST',
        'SCHEDULE:CONSTANT',
        'SCHEDULE:COMPACT',
        'SCHEDULETYPELIMITS',
    ]

    for schedule_type in schedule_types:
        for schedule in template_idf.idfobjects[schedule_type]:
            baseline_idf.copyidfobject(schedule)

    return baseline_idf

def parse_materials(baseline_idf, template_idf):
    material_types = [
        'MATERIAL',
        'MATERIAL:NOMASS',
        'WINDOWMATERIAL:SIMPLEGLAZINGSYSTEM',
        'WINDOWMATERIAL:GLAZING',
        'WINDOWMATERIAL:GAS',
        'WINDOWMATERIAL:SHADE',
        'WINDOWMATERIAL:BLIND',
        'WINDOWMATERIAL:SCREEN',
        'MATERIAL:AIRGAP',
        'MATERIAL:INFRAREDTRANSPARENT',
        'MATERIALPROPERTY:GLAZINGSPECTRALDATA',
        'MATERIALPROPERTY:MOISTUREPENETRATIONDEPTH:SETTINGS',
        'MATERIALPROPERTY:PHASECHANGE',
        'WINDOWMATERIAL:GLAZINGGROUP:THERMOCHROMIC',
        'WINDOWMATERIAL:DRAPE:EQUVALENTLAYER',
        'WINDOWMATERIAL:SHADE:EQUVALENTLAYER',
        'WINDOWMATERIAL:BLIND:EQUVALENTLAYER',
        'WINDOWMATERIAL:SCREEN:EQUVALENTLAYER',
        'WINDOWMATERIAL:GLAZING:EQUVALENTLAYER',
        'WINDOWMATERIAL:GAP:EQUVALENTLAYER',
    ]

    for material_type in material_types:
        try:
            for material in template_idf.idfobjects[material_type]:
                baseline_idf.copyidfobject(material)
        except KeyError:
            # If the material type doesn't exist in the template, just skip it
            continue

    return baseline_idf

def parse_constructions(baseline_idf, template_idf):
    construction_types = [
        'CONSTRUCTION',
        'CONSTRUCTION:INTERNALSOURCE',
        'CONSTRUCTION:CFACTORUNDERGROUNDWALL',
        'CONSTRUCTION:FFACTORGROUNDFLOOR',
        'CONSTRUCTIONPROPERTY:INTERNALHEATGAINS',
        'CONSTRUCTION:WINDOWDATAFILE',
        'CONSTRUCTION:COMPLEXFENESTRATIONSTATE',
    ]

    for construction_type in construction_types:
        try:
            for construction in template_idf.idfobjects[construction_type]:
                baseline_idf.copyidfobject(construction)
        except KeyError:
            continue

    return baseline_idf

# Update constructions to link surfaces to the correct construction
def update_constructions(baseline_idf, template_idf):
    surface_categories = ['BUILDINGSURFACE:DETAILED', 'FENESTRATIONSURFACE:DETAILED']
    template_constructions = {}

    # Step 1: Analyze template IDF and collect surface types and constructions
    for category in surface_categories:
        template_constructions[category] = defaultdict(set)
        surfaces = template_idf.idfobjects[category]
        for surface in surfaces:
            surface_type = surface.Surface_Type
            construction_name = surface.Construction_Name
            template_constructions[category][surface_type].add(construction_name)

    # Step 2: Check for ambiguity (more than one construction per surface type)
    for category in surface_categories:
        for surface_type, constructions in template_constructions[category].items():
            if len(constructions) > 1:
                raise ValueError(f"Ambiguous construction for {category} {surface_type}. "
                                 f"Found multiple constructions: {', '.join(constructions)}")

    # Step 3: If no errors, create a simplified dictionary with single construction per surface type
    simplified_constructions = {}
    for category in surface_categories:
        simplified_constructions[category] = {
            surface_type: next(iter(constructions))
            for surface_type, constructions in template_constructions[category].items()
        }

    # Step 4: Update baseline IDF with the correct construction names
    for category in surface_categories:
        surfaces = baseline_idf.idfobjects[category]
        for surface in surfaces:
            surface_type = surface.Surface_Type
            if surface_type in simplified_constructions[category]:
                surface.Construction_Name = simplified_constructions[category][surface_type]

    # # Step 5: Print summary of the updates
    # print("\nConstruction Update Summary:")
    # for category in surface_categories:
    #     print(f"\n{category}:")
    #     for surface_type, construction in simplified_constructions[category].items():
    #         print(f"  Surface Type: {surface_type}")
    #         print(f"  Updated Construction: {construction}")

    return baseline_idf

if __name__ == '__main__':
    # Set EnergyPlus idd file path
    IDF.setiddname("/Applications/EnergyPlus-24-1-0/Energy+.idd")

    # Set the path for our IDF file
    output_directory = ""
    output_idf = os.path.join(output_directory, "building_model.idf")

    based_idf_path = "segment_model.idf"
    # Now open the minimal IDF file
    base_idf = IDF(based_idf_path)

    # Parse internal loads and schedules and materials, and constructions
    template_idf = IDF("SmallOffice_90.1_2019_1A.idf")
    updated_idf = parse_internal_loads(base_idf, template_idf)
    updated_idf = parse_schedules(updated_idf, template_idf)
    updated_idf = parse_materials(updated_idf, template_idf)
    updated_idf = parse_constructions(updated_idf, template_idf)

    # Update constructions for surfaces, link the parsed constructions to the surfaces and replace the default constructions
    updated_idf = update_constructions(updated_idf, template_idf)

    # Save the updated IDF
    updated_idf.save(output_idf)

    print("Parsing complete. Updated IDF saved with internal loads, schedules, materials, and constructions.")