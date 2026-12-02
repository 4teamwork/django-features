from datetime import date
from datetime import datetime
from datetime import timezone

from constance.test import override_config
from django.contrib.contenttypes.models import ContentType
from django.http import QueryDict
from rest_framework.exceptions import ErrorDetail
from rest_framework.exceptions import ValidationError

from app.custom_field.models import CustomField
from app.custom_field.models import CustomValue
from app.custom_field.tests.factories import CustomFieldFactory
from app.custom_field.tests.factories import CustomValueFactory
from app.models import ElectionDistrict
from app.models import Municipality
from app.models import Person
from app.serializers.person import PersonMappingSerializer
from app.tests import APITestCase
from app.tests.factories import AddressFactory
from app.tests.factories import ElectionDistrictFactory
from app.tests.factories import PersonFactory


MODEL_MAPPING_FIELD = {
    "app.person": {
        "external_firstname": "firstname",
        "external_lastname": "lastname",
        "external_char_field": "char_value",
        "external_text_field": "text_value",
        "external_date_field": "date_value",
        "external_datetime_field": "datetime_value",
        "external_integer_field": "integer_value",
        "external_boolean_field": "boolean_value",
        "external_multiple_date_field": "multiple_date_value",
        "external_choice_field": "choice_value",
        "external_multiple_choice_field": "multiple_choice_value",
        "external_municipality_title": "place_of_residence.title",
        "external_election_district_title": "election_district",
        "external_addresses": "addresses",
    }
}


class MappingSerializerTestCase(APITestCase):
    # We use the app.Person mapping serializer, which implements the MappingSerializer,
    # for testing because the MappingSerializer is abstract.

    def setUp(self) -> None:
        self.person_ct = ContentType.objects.get_for_model(Person)

        self.char_field: CustomField = CustomFieldFactory(  # type: ignore
            identifier="char_value",
            content_type=self.person_ct,
            field_type=CustomField.FIELD_TYPES.CHAR,
        )
        self.text_field: CustomField = CustomFieldFactory(  # type: ignore
            identifier="text_value",
            content_type=self.person_ct,
            field_type=CustomField.FIELD_TYPES.TEXT,
        )
        self.date_field: CustomField = CustomFieldFactory(  # type: ignore
            identifier="date_value",
            content_type=self.person_ct,
            field_type=CustomField.FIELD_TYPES.DATE,
        )
        self.datetime_field: CustomField = CustomFieldFactory(  # type: ignore
            identifier="datetime_value",
            content_type=self.person_ct,
            field_type=CustomField.FIELD_TYPES.DATETIME,
        )
        self.integer_field: CustomField = CustomFieldFactory(  # type: ignore
            identifier="integer_value",
            content_type=self.person_ct,
            field_type=CustomField.FIELD_TYPES.INTEGER,
        )
        self.boolean_field: CustomField = CustomFieldFactory(  # type: ignore
            identifier="boolean_value",
            content_type=self.person_ct,
            field_type=CustomField.FIELD_TYPES.BOOLEAN,
        )
        self.multiple_date_field: CustomField = CustomFieldFactory(  # type: ignore
            identifier="multiple_date_value",
            content_type=self.person_ct,
            field_type=CustomField.FIELD_TYPES.DATE,
            multiple=True,
        )
        self.choice_field: CustomField = CustomFieldFactory(  # type: ignore
            identifier="choice_value",
            content_type=self.person_ct,
            field_type=CustomField.FIELD_TYPES.DATE,
            choice_field=True,
        )
        self.multiple_choice_field: CustomField = CustomFieldFactory(  # type: ignore
            identifier="multiple_choice_value",
            content_type=self.person_ct,
            field_type=CustomField.FIELD_TYPES.DATE,
            choice_field=True,
            multiple=True,
        )

        self.choice_1: CustomValue = CustomValueFactory(field=self.choice_field, value="2000-01-01")  # type: ignore
        self.choice_2: CustomValue = CustomValueFactory(  # type: ignore
            field=self.choice_field, value="2001-01-01"
        )

        self.multiple_choice_1: CustomValue = CustomValueFactory(  # type: ignore
            field=self.multiple_choice_field, value="2000-01-01"
        )
        self.multiple_choice_2: CustomValue = CustomValueFactory(  # type: ignore
            field=self.multiple_choice_field, value="2001-01-01"
        )
        self.multiple_choice_3: CustomValue = CustomValueFactory(  # type: ignore
            field=self.multiple_choice_field, value="2002-01-01"
        )

        self.address_1 = AddressFactory()
        self.address_2 = AddressFactory()
        self.address_3 = AddressFactory()

    @override_config(MODEL_MAPPING_FIELD=MODEL_MAPPING_FIELD)
    def test_mapping_serializer_create(self) -> None:
        election_district = ElectionDistrictFactory(title="Koeniz")

        data = {
            "external_firstname": "Hugo",
            "external_lastname": "Boss",
            "external_char_field": "Some char value",
            "external_text_field": "Some text value",
            "external_date_field": "2000-01-01",
            "external_datetime_field": "2000-01-01T12:30:00+01:00",
            "external_integer_field": 42,
            "external_boolean_field": True,
            "external_multiple_date_field": ["2000-01-01", "2001-01-01"],
            "external_choice_field": "2000-01-01",
            "external_multiple_choice_field": ["2000-01-01", "2001-01-01"],
            "external_municipality_title": "Muri",
            "external_election_district_title": "Koeniz",
            "external_addresses": [
                self.address_1.external_uid,
                self.address_2.external_uid,
            ],
        }

        serializer = PersonMappingSerializer(data=data)
        self.assertTrue(serializer.is_valid(raise_exception=True))
        instance = serializer.save()

        instance.refresh_with_custom_fields()

        self.assertEqual("Hugo", instance.firstname)
        self.assertEqual("Boss", instance.lastname)

        self.assertEqual(instance.char_value, "Some char value")
        self.assertEqual(instance.text_value, "Some text value")
        self.assertEqual(instance.date_value, date(2000, 1, 1))
        self.assertEqual(
            instance.datetime_value, datetime(2000, 1, 1, 11, 30, tzinfo=timezone.utc)
        )
        self.assertEqual(instance.integer_value, 42)
        self.assertEqual(instance.boolean_value, True)
        self.assertEqual(
            instance.multiple_date_value, [date(2000, 1, 1), date(2001, 1, 1)]
        )
        self.assertEqual(
            instance.choice_value,
            {"id": self.choice_1.id, "label": None, "value": "2000-01-01"},
        )
        self.assertEqual(
            instance.multiple_choice_value,
            [
                {"id": self.multiple_choice_1.id, "label": None, "value": "2000-01-01"},
                {"id": self.multiple_choice_2.id, "label": None, "value": "2001-01-01"},
            ],
        )

        self.assertEqual("Muri", instance.place_of_residence.title)
        self.assertEqual(1, Municipality.objects.count())

        self.assertEqual(election_district, instance.election_district)
        self.assertEqual(1, ElectionDistrict.objects.count())

        self.assertEqual(2, instance.addresses.count())
        self.assertEqual(instance, instance.addresses.first().target)
        self.assertEqual(instance, instance.addresses.last().target)

    @override_config(MODEL_MAPPING_FIELD=MODEL_MAPPING_FIELD)
    def test_mapping_serializer_update(self) -> None:
        old_election_district = ElectionDistrictFactory(title="Old")
        election_district = ElectionDistrictFactory(title="Koeniz")
        person: Person = PersonFactory(  # type: ignore
            firstname="old", lastname="old", election_district=old_election_district
        )

        person.refresh_with_custom_fields()

        data = {
            "external_firstname": "Hugo2",
            "external_lastname": "Boss2",
            "external_char_field": "Some char value2",
            "external_text_field": "Some text value2",
            "external_date_field": "2000-01-02",
            "external_datetime_field": "2000-01-02T12:30:00+01:00",
            "external_integer_field": 43,
            "external_boolean_field": False,
            "external_multiple_date_field": ["2000-01-01", "2001-02-01"],
            "external_choice_field": "2001-01-01",
            "external_multiple_choice_field": ["2000-01-01", "2002-01-01"],
            "external_municipality_title": "Koeniz",
            "external_election_district_title": "Koeniz",
            "external_addresses": [
                self.address_1.external_uid,
                self.address_3.external_uid,
            ],
        }

        serializer = PersonMappingSerializer(person, data=data)
        self.assertTrue(serializer.is_valid(raise_exception=True))
        instance = serializer.save()

        instance.refresh_with_custom_fields()

        self.assertEqual("Hugo2", instance.firstname)
        self.assertEqual("Boss2", instance.lastname)

        self.assertEqual(instance.char_value, "Some char value2")
        self.assertEqual(instance.text_value, "Some text value2")
        self.assertEqual(instance.date_value, date(2000, 1, 2))
        self.assertEqual(
            instance.datetime_value, datetime(2000, 1, 2, 11, 30, tzinfo=timezone.utc)
        )
        self.assertEqual(instance.integer_value, 43)
        self.assertEqual(instance.boolean_value, False)
        self.assertEqual(
            instance.multiple_date_value, [date(2000, 1, 1), date(2001, 2, 1)]
        )
        self.assertEqual(
            instance.choice_value,
            {"id": self.choice_2.id, "label": None, "value": "2001-01-01"},
        )
        self.assertEqual(
            instance.multiple_choice_value,
            [
                {"id": self.multiple_choice_1.id, "label": None, "value": "2000-01-01"},
                {"id": self.multiple_choice_3.id, "label": None, "value": "2002-01-01"},
            ],
        )

        self.assertEqual("Koeniz", instance.place_of_residence.title)
        self.assertEqual(1, Municipality.objects.count())

        self.assertEqual(election_district, instance.election_district)
        self.assertEqual(2, ElectionDistrict.objects.count())

        self.assertEqual(2, instance.addresses.count())
        self.assertEqual(person, instance.addresses.first().target)
        self.assertEqual(person, instance.addresses.last().target)

    @override_config(MODEL_MAPPING_FIELD=MODEL_MAPPING_FIELD)
    def test_list_mapping_serializer_create(self) -> None:
        koeniz = ElectionDistrictFactory(title="Koeniz")
        muri = ElectionDistrictFactory(title="Muri")

        data = [
            {
                "external_firstname": "Hugo",
                "external_lastname": "Boss",
                "external_election_district_title": "Koeniz",
                "external_addresses": [
                    self.address_1.external_uid,
                    self.address_2.external_uid,
                ],
            },
            {
                "external_firstname": "Stefanie",
                "external_lastname": "Muster",
                "external_election_district_title": "Muri",
                "external_addresses": [
                    self.address_3.external_uid,
                ],
            },
        ]

        serializer = PersonMappingSerializer(data=data, many=True)
        self.assertTrue(serializer.is_valid(raise_exception=True))
        serializer.save()

        hugo = Person.objects.get(firstname="Hugo")
        stefanie = Person.objects.get(firstname="Stefanie")

        self.assertEqual("Hugo", hugo.firstname)
        self.assertEqual("Boss", hugo.lastname)

        self.assertEqual("Stefanie", stefanie.firstname)
        self.assertEqual("Muster", stefanie.lastname)

        self.assertEqual(2, ElectionDistrict.objects.count())
        self.assertEqual(koeniz, hugo.election_district)
        self.assertEqual(muri, stefanie.election_district)

        self.assertEqual(2, hugo.addresses.count())
        self.assertEqual(1, stefanie.addresses.count())
        self.assertEqual(hugo, hugo.addresses.first().target)
        self.assertEqual(stefanie, stefanie.addresses.last().target)

    @override_config(MODEL_MAPPING_FIELD=MODEL_MAPPING_FIELD)
    def test_list_mapping_serializer_validation_error(self) -> None:
        data = [
            {"external_lastname": "Boss"},
            {"external_firstname": "Valid", "external_lastname": "Person"},
            {"external_lastname": "Muster"},
        ]

        serializer = PersonMappingSerializer(data=data, many=True)
        with self.assertRaises(ValidationError) as exception:
            serializer.is_valid(raise_exception=True)

        self.assertEqual(
            exception.exception.detail,
            [
                {
                    "firstname": [
                        ErrorDetail(
                            string="Dieses Feld ist zwingend erforderlich.",
                            code="required",
                        )
                    ]
                },
                {},
                {
                    "firstname": [
                        ErrorDetail(
                            string="Dieses Feld ist zwingend erforderlich.",
                            code="required",
                        )
                    ]
                },
            ],
        )

    @override_config(MODEL_MAPPING_FIELD=MODEL_MAPPING_FIELD)
    def test_form_list_errors_match_input_rows(self) -> None:
        data = QueryDict("[0]firstname=Valid&[0]lastname=Person&[1]lastname=Muster")
        serializer = PersonMappingSerializer(data=data, many=True)
        self.assertFalse(serializer.is_valid())
        self.assertEqual(len(serializer.errors), 2)
        self.assertEqual(serializer.errors[0], {})
        self.assertEqual(serializer.errors[1]["firstname"][0].code, "required")

    @override_config(MODEL_MAPPING_FIELD=MODEL_MAPPING_FIELD)
    def test_list_level_error_retains_its_key(self) -> None:
        serializer = PersonMappingSerializer(data=[], many=True, allow_empty=False)
        self.assertFalse(serializer.is_valid())
        self.assertEqual(serializer.errors["non_field_errors"][0].code, "empty")

    @override_config(MODEL_MAPPING_FIELD=MODEL_MAPPING_FIELD)
    def test_configured_value_dictionary_and_id_fallback(self) -> None:
        for key in ["value", "id"]:
            serializer = PersonMappingSerializer(
                data={
                    "external_firstname": "Test",
                    "external_lastname": "Person",
                    "external_choice_field": {key: self.choice_1.value},
                    "external_multiple_choice_field": [
                        {key: self.multiple_choice_2.value},
                        self.multiple_choice_1.value,
                    ],
                }
            )
            self.assertTrue(serializer.is_valid(raise_exception=True))
            self.assertEqual(serializer.validated_data["choice_value"], self.choice_1)
            self.assertEqual(
                list(serializer.validated_data["multiple_choice_value"]),
                [self.multiple_choice_1, self.multiple_choice_2],
            )

    @override_config(MODEL_MAPPING_FIELD=MODEL_MAPPING_FIELD)
    def test_invalid_choice_list_does_not_write_partial_mapping(self) -> None:
        before = Person.objects.count()
        for invalid in [{}, {"value": []}, {"id": {"nested": 1}}]:
            serializer = PersonMappingSerializer(
                data={
                    "external_firstname": "Test",
                    "external_lastname": "Person",
                    "external_multiple_choice_field": [
                        {"value": self.multiple_choice_1.value},
                        invalid,
                    ],
                }
            )
            self.assertFalse(serializer.is_valid())
            self.assertEqual(
                serializer.errors["multiple_choice_value"][0].code, "invalid"
            )
            self.assertEqual(Person.objects.count(), before)
