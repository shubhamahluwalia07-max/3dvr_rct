from datetime import datetime, timezone
import enum
from flask_sqlalchemy import SQLAlchemy

# Initialize the db object. 
# This will be bound to the Flask application during initialization.
db = SQLAlchemy()

class Gender(enum.Enum):
    MALE = "Male"
    FEMALE = "Female"
    OTHER = "Other"

class FractureRegion(enum.Enum):
    UPPER_LIMB = "Upper Limb"
    LOWER_LIMB = "Lower Limb"
    PELVIS = "Pelvis"
    ACETABULUM = "Acetabulum"
    OTHER = "Other"

class AssessmentInterval(enum.Enum):
    BASELINE = "Baseline"
    WEEKS_6 = "6 Weeks"
    MONTHS_3 = "3 Months"
    MONTHS_6 = "6 Months"
    MONTHS_12 = "12 Months"

# Joel Matta Radiographic Outcome Enums
class ArticularStepOff(enum.Enum):
    ZERO_MM = "0mm"
    LE_1MM = "<=1mm"
    GT_1_2MM = ">1-2mm"
    GT_2MM = ">2mm"

class ArticularGap(enum.Enum):
    ZERO_MM = "0mm"
    LE_1MM = "<=1mm"
    GT_1_2MM = ">1-2mm"
    GT_2MM = ">2mm"

class AcetabularRoofAngle(enum.Enum):
    LT_10 = "<10"
    TEN_TO_FIFTEEN = "10-15"
    GT_15 = ">15"

class JointCongruency(enum.Enum):
    ANATOMIC = "Anatomic"
    NEAR_ANATOMIC = "Near Anatomic"
    POOR = "Poor"

class OsteoarthritisProgression(enum.Enum):
    NONE = "None"
    MILD = "Mild"
    MODERATE = "Moderate"
    SEVERE = "Severe"


class PatientCRF(db.Model):
    """
    Patient Case Record Form (CRF) - Parent Table
    Stores demographic, registration and baseline injury details.
    """
    __tablename__ = 'patient_crf'

    id = db.Column(db.Integer, primary_key=True)
    name = db.Column(db.String(100), nullable=False)
    cr_no = db.Column(db.String(50), unique=True, nullable=False)  # Case Record Number
    randomisation_no = db.Column(db.String(50), unique=True, nullable=False)
    age = db.Column(db.Integer, nullable=False)
    gender = db.Column(db.Enum(Gender), nullable=False)
    diagnosis = db.Column(db.Text, nullable=True)
    fracture_region = db.Column(db.Enum(FractureRegion), nullable=False)
    mechanism_of_injury = db.Column(db.String(255), nullable=True)
    treatment = db.Column(db.String(255), nullable=True)
    custom_fabricated_model_path = db.Column(db.String(255), nullable=True)
    created_at = db.Column(db.DateTime, default=lambda: datetime.now(timezone.utc))

    # Relationships (One-to-Many to capture longitudinal outcomes at multiple visits)
    dash_scores = db.relationship(
        'DashScore', 
        back_populates='patient', 
        cascade='all, delete-orphan'
    )
    lefs_scores = db.relationship(
        'LefsScore', 
        back_populates='patient', 
        cascade='all, delete-orphan'
    )
    joel_matta_scores = db.relationship(
        'JoelMattaScore', 
        back_populates='patient', 
        cascade='all, delete-orphan'
    )
    blood_loss_records = db.relationship(
        'PicadoLopezBloodLoss', 
        back_populates='patient', 
        cascade='all, delete-orphan'
    )

    @property
    def dash_score(self):
        return self.dash_scores[-1] if self.dash_scores else None

    @property
    def lefs_score(self):
        return self.lefs_scores[-1] if self.lefs_scores else None

    @property
    def joel_matta_score(self):
        return self.joel_matta_scores[-1] if self.joel_matta_scores else None

    @property
    def blood_loss(self):
        return self.blood_loss_records[-1] if self.blood_loss_records else None

    def __repr__(self):
        return f"<PatientCRF id={self.id} cr_no='{self.cr_no}' name='{self.name}'>"


class DashScore(db.Model):
    """
    DASH (Disabilities of the Arm, Shoulder and Hand) Score Table
    Stores 30 questions evaluated on a scale of 1 to 5.
    """
    __tablename__ = 'dash_scores'

    id = db.Column(db.Integer, primary_key=True)
    patient_id = db.Column(db.Integer, db.ForeignKey('patient_crf.id'), nullable=False)
    visit = db.Column(db.Enum(AssessmentInterval), nullable=False, default=AssessmentInterval.BASELINE)
    date_completed = db.Column(db.Date, default=lambda: datetime.now(timezone.utc).date(), nullable=False)

    # Generate item_1 to item_30 dynamically for mapping, but defined explicitly in SQLAlchemy
    # We add CheckConstraints to ensure the values stored are between 1 and 5.
    # item_1 to item_30 are nullable to support missing data.
    # In python we define these columns:
    item_1 = db.Column(db.Integer, db.CheckConstraint('item_1 >= 1 AND item_1 <= 5'))
    item_2 = db.Column(db.Integer, db.CheckConstraint('item_2 >= 1 AND item_2 <= 5'))
    item_3 = db.Column(db.Integer, db.CheckConstraint('item_3 >= 1 AND item_3 <= 5'))
    item_4 = db.Column(db.Integer, db.CheckConstraint('item_4 >= 1 AND item_4 <= 5'))
    item_5 = db.Column(db.Integer, db.CheckConstraint('item_5 >= 1 AND item_5 <= 5'))
    item_6 = db.Column(db.Integer, db.CheckConstraint('item_6 >= 1 AND item_6 <= 5'))
    item_7 = db.Column(db.Integer, db.CheckConstraint('item_7 >= 1 AND item_7 <= 5'))
    item_8 = db.Column(db.Integer, db.CheckConstraint('item_8 >= 1 AND item_8 <= 5'))
    item_9 = db.Column(db.Integer, db.CheckConstraint('item_9 >= 1 AND item_9 <= 5'))
    item_10 = db.Column(db.Integer, db.CheckConstraint('item_10 >= 1 AND item_10 <= 5'))
    item_11 = db.Column(db.Integer, db.CheckConstraint('item_11 >= 1 AND item_11 <= 5'))
    item_12 = db.Column(db.Integer, db.CheckConstraint('item_12 >= 1 AND item_12 <= 5'))
    item_13 = db.Column(db.Integer, db.CheckConstraint('item_13 >= 1 AND item_13 <= 5'))
    item_14 = db.Column(db.Integer, db.CheckConstraint('item_14 >= 1 AND item_14 <= 5'))
    item_15 = db.Column(db.Integer, db.CheckConstraint('item_15 >= 1 AND item_15 <= 5'))
    item_16 = db.Column(db.Integer, db.CheckConstraint('item_16 >= 1 AND item_16 <= 5'))
    item_17 = db.Column(db.Integer, db.CheckConstraint('item_17 >= 1 AND item_17 <= 5'))
    item_18 = db.Column(db.Integer, db.CheckConstraint('item_18 >= 1 AND item_18 <= 5'))
    item_19 = db.Column(db.Integer, db.CheckConstraint('item_19 >= 1 AND item_19 <= 5'))
    item_20 = db.Column(db.Integer, db.CheckConstraint('item_20 >= 1 AND item_20 <= 5'))
    item_21 = db.Column(db.Integer, db.CheckConstraint('item_21 >= 1 AND item_21 <= 5'))
    item_22 = db.Column(db.Integer, db.CheckConstraint('item_22 >= 1 AND item_22 <= 5'))
    item_23 = db.Column(db.Integer, db.CheckConstraint('item_23 >= 1 AND item_23 <= 5'))
    item_24 = db.Column(db.Integer, db.CheckConstraint('item_24 >= 1 AND item_24 <= 5'))
    item_25 = db.Column(db.Integer, db.CheckConstraint('item_25 >= 1 AND item_25 <= 5'))
    item_26 = db.Column(db.Integer, db.CheckConstraint('item_26 >= 1 AND item_26 <= 5'))
    item_27 = db.Column(db.Integer, db.CheckConstraint('item_27 >= 1 AND item_27 <= 5'))
    item_28 = db.Column(db.Integer, db.CheckConstraint('item_28 >= 1 AND item_28 <= 5'))
    item_29 = db.Column(db.Integer, db.CheckConstraint('item_29 >= 1 AND item_29 <= 5'))
    item_30 = db.Column(db.Integer, db.CheckConstraint('item_30 >= 1 AND item_30 <= 5'))

    # Relationship back to parent
    patient = db.relationship('PatientCRF', back_populates='dash_scores')

    @property
    def calculated_score(self):
        """
        Calculates the DASH score.
        Formula: (((sum of n completed responses) / n) - 1) * 25
        Only calculates if at least 27 of the 30 items are completed.
        Returns: Float score (0 to 100) or None if fewer than 27 items are completed.
        """
        items = [getattr(self, f'item_{i}') for i in range(1, 31)]
        completed = [val for val in items if val is not None]
        n = len(completed)
        if n < 27:
            return None
        raw_score = ((sum(completed) / n) - 1.0) * 25.0
        return round(raw_score, 2)

    def __repr__(self):
        return f"<DashScore id={self.id} patient_id={self.patient_id} calculated_score={self.calculated_score}>"


class LefsScore(db.Model):
    """
    LEFS (Lower Extremity Functional Scale) Score Table
    Stores 20 questions evaluated on a scale of 0 to 4.
    """
    __tablename__ = 'lefs_scores'

    id = db.Column(db.Integer, primary_key=True)
    patient_id = db.Column(db.Integer, db.ForeignKey('patient_crf.id'), nullable=False)
    visit = db.Column(db.Enum(AssessmentInterval), nullable=False, default=AssessmentInterval.BASELINE)
    date_completed = db.Column(db.Date, default=lambda: datetime.now(timezone.utc).date(), nullable=False)

    # 20 item columns with constraints ensuring values are between 0 and 4.
    item_1 = db.Column(db.Integer, db.CheckConstraint('item_1 >= 0 AND item_1 <= 4'))
    item_2 = db.Column(db.Integer, db.CheckConstraint('item_2 >= 0 AND item_2 <= 4'))
    item_3 = db.Column(db.Integer, db.CheckConstraint('item_3 >= 0 AND item_3 <= 4'))
    item_4 = db.Column(db.Integer, db.CheckConstraint('item_4 >= 0 AND item_4 <= 4'))
    item_5 = db.Column(db.Integer, db.CheckConstraint('item_5 >= 0 AND item_5 <= 4'))
    item_6 = db.Column(db.Integer, db.CheckConstraint('item_6 >= 0 AND item_6 <= 4'))
    item_7 = db.Column(db.Integer, db.CheckConstraint('item_7 >= 0 AND item_7 <= 4'))
    item_8 = db.Column(db.Integer, db.CheckConstraint('item_8 >= 0 AND item_8 <= 4'))
    item_9 = db.Column(db.Integer, db.CheckConstraint('item_9 >= 0 AND item_9 <= 4'))
    item_10 = db.Column(db.Integer, db.CheckConstraint('item_10 >= 0 AND item_10 <= 4'))
    item_11 = db.Column(db.Integer, db.CheckConstraint('item_11 >= 0 AND item_11 <= 4'))
    item_12 = db.Column(db.Integer, db.CheckConstraint('item_12 >= 0 AND item_12 <= 4'))
    item_13 = db.Column(db.Integer, db.CheckConstraint('item_13 >= 0 AND item_13 <= 4'))
    item_14 = db.Column(db.Integer, db.CheckConstraint('item_14 >= 0 AND item_14 <= 4'))
    item_15 = db.Column(db.Integer, db.CheckConstraint('item_15 >= 0 AND item_15 <= 4'))
    item_16 = db.Column(db.Integer, db.CheckConstraint('item_16 >= 0 AND item_16 <= 4'))
    item_17 = db.Column(db.Integer, db.CheckConstraint('item_17 >= 0 AND item_17 <= 4'))
    item_18 = db.Column(db.Integer, db.CheckConstraint('item_18 >= 0 AND item_18 <= 4'))
    item_19 = db.Column(db.Integer, db.CheckConstraint('item_19 >= 0 AND item_19 <= 4'))
    item_20 = db.Column(db.Integer, db.CheckConstraint('item_20 >= 0 AND item_20 <= 4'))

    # Relationship back to parent
    patient = db.relationship('PatientCRF', back_populates='lefs_scores')

    @property
    def calculated_score(self):
        """
        Calculates the LEFS score.
        Formula: Sum of all 20 columns.
        Returns: Integer score (0 to 80) or None if any of the columns are missing (null).
        """
        items = [getattr(self, f'item_{i}') for i in range(1, 21)]
        if any(val is None for val in items):
            return None  # Standard clinical definition requires all items to be completed
        return sum(items)

    def __repr__(self):
        return f"<LefsScore id={self.id} patient_id={self.patient_id} calculated_score={self.calculated_score}>"


class JoelMattaScore(db.Model):
    """
    Joel Matta Radiographic Evaluation Score for Pelvis/Acetabular Fractures.
    Evaluates articular displacement, congruity, and secondary degeneration.
    """
    __tablename__ = 'joel_matta_scores'

    id = db.Column(db.Integer, primary_key=True)
    patient_id = db.Column(db.Integer, db.ForeignKey('patient_crf.id'), nullable=False)
    visit = db.Column(db.Enum(AssessmentInterval), nullable=False, default=AssessmentInterval.BASELINE)
    date_completed = db.Column(db.Date, default=lambda: datetime.now(timezone.utc).date(), nullable=False)

    # Radiographic findings fields matching the specified Enum classifications
    articular_step_off = db.Column(db.Enum(ArticularStepOff), nullable=False)
    articular_gap = db.Column(db.Enum(ArticularGap), nullable=False)
    acetabular_roof_angle = db.Column(db.Enum(AcetabularRoofAngle), nullable=False)
    joint_congruency = db.Column(db.Enum(JointCongruency), nullable=False)
    osteoarthritis_progression = db.Column(db.Enum(OsteoarthritisProgression), nullable=False)

    # Relationship back to parent
    patient = db.relationship('PatientCRF', back_populates='joel_matta_scores')

    def __repr__(self):
        return (f"<JoelMattaScore id={self.id} patient_id={self.patient_id} "
                f"step_off='{self.articular_step_off.value}' gap='{self.articular_gap.value}'>")


class PicadoLopezBloodLoss(db.Model):
    """
    Picado-Lopez Blood Loss Calculator
    Stores Hb values and patient weight to estimate intraoperative and postoperative blood loss.
    """
    __tablename__ = 'picado_lopez_blood_loss'

    id = db.Column(db.Integer, primary_key=True)
    patient_id = db.Column(db.Integer, db.ForeignKey('patient_crf.id'), nullable=False)
    visit = db.Column(db.Enum(AssessmentInterval), nullable=False, default=AssessmentInterval.BASELINE)
    date_completed = db.Column(db.Date, default=lambda: datetime.now(timezone.utc).date(), nullable=False)

    # Input parameters
    pre_op_hb = db.Column(db.Float, nullable=False)        # Pre-operative Hemoglobin (g/dL)
    post_op_hb = db.Column(db.Float, nullable=False)      # Post-operative Hemoglobin (g/dL)
    patient_weight_kg = db.Column(db.Float, nullable=False) # Patient Weight (kg)

    # Relationship back to parent
    patient = db.relationship('PatientCRF', back_populates='blood_loss_records')

    @property
    def estimated_blood_loss(self):
        """
        Calculates Estimated Blood Loss (EBL) in milliliters (mL) using the Picado-Lopez formula:
        1. Estimated Blood Volume (EBV) = patient_weight_kg * 70
        2. EBL = EBV * 2 * ((pre_op_hb - post_op_hb) / (pre_op_hb + post_op_hb))
        Returns: Estimated Blood Loss (Float in mL) rounded to 2 decimal places, 
                 or None if values are missing.
        """
        if self.pre_op_hb is None or self.post_op_hb is None or self.patient_weight_kg is None:
            return None
        
        # Validation checks to prevent division by zero or nonsensical values
        if self.pre_op_hb + self.post_op_hb <= 0 or self.patient_weight_kg <= 0:
            return 0.0

        ebv = self.patient_weight_kg * 70.0
        ebl = ebv * 2.0 * ((self.pre_op_hb - self.post_op_hb) / (self.pre_op_hb + self.post_op_hb))
        return round(ebl, 2)

    def __repr__(self):
        return (f"<PicadoLopezBloodLoss id={self.id} patient_id={self.patient_id} "
                f"estimated_blood_loss={self.estimated_blood_loss} mL>")
