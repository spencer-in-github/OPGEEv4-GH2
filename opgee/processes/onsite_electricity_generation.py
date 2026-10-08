#
# NewProcess class
#
# Author: Spencer Zhihao Zhang
#
# Copyright (c) [2025] [Stanford University].
# See LICENSE.txt for license details.
#

import numpy as np
from openpyxl.styles.builtins import output

from .shared import get_energy_consumption
from ..combine_streams import combine_streams
from ..core import TemperaturePressure
from ..emissions import EM_COMBUSTION, EM_OTHER
from ..units import ureg
from ..error import OpgeeException
from ..log import getLogger
from ..process import Process
from ..stream import Stream
from ..thermodynamics import Gas
from ..energy import EN_ELECTRICITY, EN_NATURAL_GAS, EN_DIESEL
from .shared import get_energy_carrier

_logger = getLogger(__name__)


class OnsiteElectricityGeneration(Process):
    """
    A class to convert an input gas stream into electricity based on given efficiency and composition,
    and to record the resulting emissions.
    """

    def __init__(self, name, **kwargs):
        super().__init__(name, **kwargs)

        # Declare required inputs/outputs.
        self._required_inputs = [
            "gas",
            "iteration gas"
        ]

        self._required_outputs = [
            "H2",
            "gas"
        ]

        self.model = self.field.model
        self.efficiency = 0.40  # TODO add an attribute

        # Initialize other necessary attributes.
        self.cache_attributes()

    def cache_attributes(self):
        """
        Cache attributes or calculations needed for the process.
        """
        self.slip_rate = self.field.attr("slip_rate")
        self.waste_P = self.field.attr("PSA_waste_gas_P")
        self.waste_T = self.field.attr("PSA_waste_gas_T")
        self.waste_gas_reinjection_option = self.field.attr("onsite_generation_waste_gas_reinjection")
        self.electricity_source = self.field.attr("electricity_source")
        self.grid_EF = self.field.attr("grid_electricity_EF")
        self.renewable_EF = self.field.attr("renewable_electricity_EF")
        self.diesel_generator_efficiency = self.field.attr("diesel_generator_efficiency")

    def run(self, analysis):
        """
        Execute the process simulation.

        Args:
            analysis: The analysis context for running the simulation.
        
        Returns:
            None
        """
        self.print_running_msg()

        gas_in = self.find_input_stream("gas")
        waste_gas_in = self.find_output_stream("gas")
        tp = TemperaturePressure(self.waste_T, self.waste_P)
        H2_in = self.find_output_stream("H2")
        H2_in.set_gas_flow_rate("H2", gas_in.gas_flow_rate("H2") * (1 - self.slip_rate))

        waste_gas_in.copy_gas_rates_from(gas_in,
                                         tp=tp)  # TODO: the TP of waste stream should change based on the exiting P from PSA
        waste_gas_in.subtract_rates_from(H2_in)

        # save the waste gas composition to stream dict before burning
        waste_gas_before_burn = Stream("waste_gas_before_burn", tp, src_name=self.name, dst_name="", parent=self.field)
        waste_gas_before_burn.copy_flow_rates_from(waste_gas_in)
        self.field.add_stream(waste_gas_before_burn)

        # step 1 calculate how much total electricity we actually need from all processes
        energy_list = [proc.energy.get_rate("Electricity") for proc in self.field.processes() if proc != self]
        required_energy = sum(energy_list)
        # debug purpose: to check which process is using so much energy:
        process_energy_dict = {proc.name: proc.energy.get_rate("Electricity") for proc in self.field.processes() if proc != self}

        if self.electricity_source != "onsite_waste_gas":
            self.supply_from_external_source(waste_gas_in, required_energy)
            self.set_iteration_value(required_energy)
            self.set_embodied_emissions()
            return

        # step 2 calculate the energy density of the current gas stream
        # step 3 calculate how much electricity can be generated from the current gas stream
        energy_flow_rate_from_waste = self.energy_rates(waste_gas_in) # mmbtu/d
        waste_mass_flow_rate = waste_gas_in.total_flow_rate() # t/d
        waste_heating_value = energy_flow_rate_from_waste.to('MJ/d') / waste_mass_flow_rate.to('kg/d') # MJ/kg
        # self.field.save_process_data(burned_waste_gas_mass_t_d=waste_mass_flow_rate.magnitude)
        # self.field.save_process_data(burned_waste_gas_energy_mmbtu_d=energy_flow_rate_from_waste.magnitude)
        self.field.save_process_data(waste_heating_value_mj_kg=waste_heating_value.to('MJ/kg').magnitude)

        electricity_rate_from_waste = energy_flow_rate_from_waste * self.efficiency  # mmbtu/day

        # record emissions
        emissions = self.emissions
        emission_stream = Stream("emission_stream", tp=waste_gas_in.tp)

        if self.waste_gas_reinjection_option == 1: # 1 for reinjection
            # burn waste gas first
            percentage_waste_gas_burned = required_energy / electricity_rate_from_waste
            waste_gas_emission_flow_rate = emission_stream.add_combustion_CO2_from(waste_gas_in, factor=(
                percentage_waste_gas_burned if percentage_waste_gas_burned < 1 else 1))
            waste_gas_emission_rate = waste_gas_emission_flow_rate.to('g/d').magnitude / energy_flow_rate_from_waste.to(
                'MJ/d').magnitude if energy_flow_rate_from_waste is not None or 0 else 0
            self.field.save_process_data(waste_gas_emission_rate_g_MJ=waste_gas_emission_rate)

        if self.waste_gas_reinjection_option == 0: # 0 for venting
            percentage_waste_gas_burned = 1
            waste_gas_emission_flow_rate = emission_stream.add_combustion_CO2_from(waste_gas_in, factor=percentage_waste_gas_burned)
            waste_gas_emission_rate = waste_gas_emission_flow_rate.to('g/d').magnitude / energy_flow_rate_from_waste.to(
                'MJ/d').magnitude if energy_flow_rate_from_waste is not None or 0 else 0
            self.field.save_process_data(waste_gas_emission_rate_g_MJ=waste_gas_emission_rate)

        burned_waste_gas_mass_t_d = waste_mass_flow_rate * percentage_waste_gas_burned
        burned_waste_gas_energy_mmbtu_d = energy_flow_rate_from_waste * percentage_waste_gas_burned
        self.field.save_process_data(burned_waste_gas_mass_t_d=burned_waste_gas_mass_t_d.to('t/d').magnitude)
        self.field.save_process_data(burned_waste_gas_energy_mmbtu_d=burned_waste_gas_energy_mmbtu_d.to('mmbtu/d').magnitude)
        self.field.save_process_data(
            percentage_waste_gas_burned=percentage_waste_gas_burned if percentage_waste_gas_burned < 1 else 1)
        waste_gas_in.multiply_flow_rates(1 - (percentage_waste_gas_burned if percentage_waste_gas_burned < 1 else 1))

        # check if waste gas was sufficient
        remaining_energy_needed = required_energy - electricity_rate_from_waste * (
            percentage_waste_gas_burned if percentage_waste_gas_burned < 1 else 1)

        percentage_H2_burned = 0
        ng_combustion_co2 = None
        if remaining_energy_needed > 0:
            energy_flow_rate_from_H2 = self.energy_rates(H2_in)
            electricity_rate_from_H2 = energy_flow_rate_from_H2 * self.efficiency  # mmbtu/day
            percentage_H2_burned = remaining_energy_needed / electricity_rate_from_H2

            if percentage_H2_burned > 0.5:
                energy_use = self.energy
                energy_carrier = get_energy_carrier(EN_NATURAL_GAS)
                # remaining_energy_needed is the ELECTRICITY shortfall, not fuel energy -- divide
                # by self.efficiency to get the gross NG fuel that must be burned to cover it,
                # consistent with how waste gas and H2 are handled everywhere else in this process.
                # Previously this set the NG rate equal to remaining_energy_needed directly, which
                # implicitly assumed a 100% NG-to-electricity conversion efficiency and understated
                # NG combustion CO2 (and therefore CI, in every scenario where this branch fires) by
                # a factor of 1/efficiency (2.5x at the default 40% efficiency).
                energy_use.set_rate(energy_carrier, remaining_energy_needed / self.efficiency)
                percentage_H2_burned = 0
                # Captured, not written via set_combustion_emissions(): the unconditional
                # emissions.set_from_stream(EM_COMBUSTION, ...) below would otherwise overwrite
                # (not accumulate) whatever that call wrote, silently discarding the imported
                # natural gas's CO2 every time this branch fires.
                ng_combustion_co2 = self.compute_emission_combustion()

            em2 = Stream("emission_stream2", tp=H2_in.tp)
            em2.add_combustion_CO2_from(H2_in, factor=(percentage_H2_burned if percentage_H2_burned < 1 else 1))
            emission_stream = combine_streams([emission_stream, em2])


        self.field.save_process_data(percentage_H2_burned=percentage_H2_burned)
        # output burnt h2 mass as well
        burned_H2_mass_t_d = H2_in.total_flow_rate() * percentage_H2_burned # t/d
        self.field.save_process_data(burned_H2_mass_t_d = burned_H2_mass_t_d.to('t/d').magnitude)
        H2_in.multiply_flow_rates(1 - (percentage_H2_burned if percentage_H2_burned < 1 else 1))
        # set_from_stream (overwrite, not accumulate) is intentional: this process is re-run by
        # the recycle-stream iteration solver, and each call must fully determine this iteration's
        # combustion emissions on its own rather than compounding across repeated calls.
        emissions.set_from_stream(EM_COMBUSTION, emission_stream)
        if ng_combustion_co2 is not None:
            # Added once, immediately after the set above, within this same call — so it can
            # never compound across iterations, but the imported-gas CO2 is no longer lost.
            emissions.add_rate(EM_COMBUSTION, "CO2", ng_combustion_co2)

        # # step 5 record energy used
        # # TODO: this is commented out bcuz we are producing energy
        # # not generating energy
        # # the required energy amount is documented at each energy-consuming process
        # energy_use = self.energy
        # energy_use.set_rate(EN_ELECTRICITY, required_energy)

        self.set_iteration_value(required_energy)

        self.set_embodied_emissions()

    def supply_from_external_source(self, waste_gas_in, required_energy):
        """
        Meet the field's electricity demand from a source other than the PSA tail gas:
        grid electricity, renewable electricity, or an onsite diesel generator.

        The tail gas is then not used for power. With waste gas reinjection (option 1) all of it
        flows on to the reinjection compressor; otherwise (option 0) it is combusted for disposal,
        as in the onsite case, but without energy recovery. No product H2 or imported natural gas
        is burned.

        Purchased electricity is charged at a life-cycle emission factor (g CO2e/kWh), booked as
        "Other" CO2. The diesel generator burns required_energy / efficiency of diesel; its
        combustion CO2 is booked as "Combustion" and the diesel upstream (well-to-tank) burden
        from upstream-CI.csv as "Other".

        :param waste_gas_in: (Stream) PSA tail gas, leaving this process
        :param required_energy: (pint.Quantity) electricity demand of all other processes
        :return: none
        """
        field = self.field
        emissions = self.emissions
        emission_stream = Stream("emission_stream", tp=waste_gas_in.tp)

        percentage_waste_gas_burned = 0 if self.waste_gas_reinjection_option == 1 else 1
        if percentage_waste_gas_burned:
            emission_stream.add_combustion_CO2_from(waste_gas_in, factor=1)

        burned_waste_gas_energy = self.energy_rates(waste_gas_in) * percentage_waste_gas_burned
        field.save_process_data(percentage_waste_gas_burned=percentage_waste_gas_burned)
        field.save_process_data(
            burned_waste_gas_mass_t_d=(waste_gas_in.total_flow_rate() * percentage_waste_gas_burned).to('t/d').m)
        field.save_process_data(burned_waste_gas_energy_mmbtu_d=burned_waste_gas_energy.to('mmbtu/d').m)
        field.save_process_data(percentage_H2_burned=0)
        field.save_process_data(burned_H2_mass_t_d=0)
        waste_gas_in.multiply_flow_rates(1 - percentage_waste_gas_burned)

        # set_from_stream overwrites, so repeated calls by the recycle solver don't accumulate
        emissions.set_from_stream(EM_COMBUSTION, emission_stream)

        electricity = ureg.Quantity(required_energy.to("mmbtu/day").m, "mmbtu/day")
        electricity_kWh = electricity.to("kWh/day")

        if self.electricity_source == "grid":
            emissions.set_rate(EM_OTHER, "CO2", (electricity_kWh * self.grid_EF).to("tonne/day"))

        elif self.electricity_source == "renewable":
            emissions.set_rate(EM_OTHER, "CO2", (electricity_kWh * self.renewable_EF).to("tonne/day"))

        elif self.electricity_source == "diesel_generator":
            diesel = electricity / self.diesel_generator_efficiency
            self.energy.set_rate(get_energy_carrier("Diesel_engine"), diesel)
            emissions.add_rate(EM_COMBUSTION, "CO2", self.compute_emission_combustion())
            upstream_EF = field.upstream_CI.loc[EN_DIESEL, "EF"]
            if not isinstance(upstream_EF, ureg.Quantity):
                upstream_EF = ureg.Quantity(upstream_EF, "g/mmbtu")
            emissions.set_rate(EM_OTHER, "CO2", (diesel * upstream_EF).to("tonne/day"))

        else:
            raise OpgeeException(f"{self.name}: unknown electricity_source '{self.electricity_source}'")

    def energy_rates(self, input):
        return self.field.gas.energy_flow_rate(input)
