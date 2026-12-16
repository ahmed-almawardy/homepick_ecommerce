export interface MenuLink { key: string; category: string; search?: string }
export interface MenuGroup { title: string; image: string; description: string; items: MenuLink[] }
export interface MenuItem { key: string; category: string; groups: MenuGroup[] }

export const storeNavigation: MenuItem[] = [
  {
    key: 'cookers', category: 'Cookers', groups: [
      { title: 'menu.gasCookers', image: '/images/menu/gas-cookers.webp', description: 'menuDescription.gasCookers', items: [
        { key: 'menu.gasCookers', category: 'Cookers', search: 'gas cooker' },
        { key: 'menu.freestandingCookers', category: 'Cookers', search: 'freestanding cooker' },
      ] },
      { title: 'menu.electricCookers', image: '/images/menu/electric-cookers.webp', description: 'menuDescription.electricCookers', items: [
        { key: 'menu.electricCookers', category: 'Cookers', search: 'electric cooker' },
        { key: 'menu.builtInCookers', category: 'Cookers', search: 'built-in cooker' },
      ] },
    ],
  },
  {
    key: 'smallAppliances', category: 'Small Home Appliances', groups: [
      { title: 'menu.microwave', image: '/images/menu/microwaves.webp', description: 'menuDescription.microwave', items: [
        { key: 'menu.convectionMicrowave', category: 'Small Home Appliances' },
        { key: 'menu.grillMicrowave', category: 'Small Home Appliances' },
        { key: 'menu.soloMicrowave', category: 'Small Home Appliances' },
      ] },
      { title: 'menu.electricOven', image: '/images/menu/electric-ovens.webp', description: 'menuDescription.electricOven', items: [{ key: 'menu.electricOven', category: 'Small Home Appliances' }] },
      { title: 'menu.vacuumCleaner', image: '/images/menu/vacuum-cleaners.webp', description: 'menuDescription.vacuumCleaner', items: [
        { key: 'menu.baglessVacuum', category: 'Small Home Appliances' },
        { key: 'menu.vacuumWithBag', category: 'Small Home Appliances' },
      ] },
      { title: 'menu.clothesIron', image: '/images/menu/clothes-irons.webp', description: 'menuDescription.clothesIron', items: [{ key: 'menu.clothesIron', category: 'Small Home Appliances' }] },
      { title: 'menu.heater', image: '/images/menu/room-heaters.webp', description: 'menuDescription.heater', items: [{ key: 'menu.heater', category: 'Small Home Appliances' }] },
      { title: 'menu.waterAppliances', image: '/images/menu/water-appliances.webp', description: 'menuDescription.waterAppliances', items: [
        { key: 'menu.waterDispenser', category: 'Small Home Appliances' },
        { key: 'menu.waterFilters', category: 'Small Home Appliances' },
        { key: 'menu.waterCooler', category: 'Small Home Appliances' },
        { key: 'menu.iceBox', category: 'Small Home Appliances' },
      ] },
      { title: 'menu.kitchenAppliances', image: '/images/menu/kitchen-appliances.webp', description: 'menuDescription.kitchenAppliances', items: [
        { key: 'menu.foodProcessor', category: 'Small Home Appliances' },
        { key: 'menu.handBlender', category: 'Small Home Appliances' },
        { key: 'menu.handMixer', category: 'Small Home Appliances' },
        { key: 'menu.electricGrill', category: 'Small Home Appliances' },
        { key: 'menu.kitchenMachine', category: 'Small Home Appliances' },
        { key: 'menu.kettle', category: 'Small Home Appliances' },
        { key: 'menu.blender', category: 'Small Home Appliances' },
        { key: 'menu.chopper', category: 'Small Home Appliances' },
        { key: 'menu.sandwichMaker', category: 'Small Home Appliances' },
        { key: 'menu.coffeeMachine', search:'Espresso', category: 'Small Home Appliances' },
      ] },
      { title: 'menu.waterHeaters', image: '/images/menu/water-heaters.webp', description: 'menuDescription.waterHeaters', items: [
        { key: 'menu.electricWaterHeater', category: 'Small Home Appliances' },
        { key: 'menu.gasWaterHeater', category: 'Small Home Appliances' },
        { key: 'menu.instantWaterHeater', category: 'Small Home Appliances' },
      ] },
      { title: 'menu.fans', image: '/images/menu/fans.webp', description: 'menuDescription.fans', items: [
        { key: 'menu.standFans', category: 'Small Home Appliances' },
        { key: 'menu.wallFans', category: 'Small Home Appliances' },
        { key: 'menu.deskFans', category: 'Small Home Appliances' },
        { key: 'menu.ceilingFans', category: 'Small Home Appliances' },
        { key: 'menu.boxFans', category: 'Small Home Appliances' },
        { key: 'menu.ventilators', category: 'Small Home Appliances' },
      ] },
      { title: 'menu.airCooler', image: '/images/menu/air-coolers.webp', description: 'menuDescription.airCooler', items: [{ key: 'menu.airCooler', category: 'Small Home Appliances' }] },
    ],
  },
  {
    key: 'televisions', category: 'Televisions', groups: [
      { title: 'menu.smartTvs', image: '/images/menu/smart-tvs.webp', description: 'menuDescription.smartTvs', items: [{ key: 'menu.smartTvs', category: 'Televisions' }] },
      { title: 'menu.ledTvs', image: '/images/menu/led-tvs.webp', description: 'menuDescription.ledTvs', items: [{ key: 'menu.ledTvs', category: 'Televisions' }] },
      { title: 'menu.largeScreens', image: '/images/menu/large-screen-tvs.webp', description: 'menuDescription.largeScreens', items: [{ key: 'menu.largeScreens', category: 'Televisions' }] },
    ],
  },
  {
    key: 'cooling', category: 'Cooling Appliances', groups: [
      { title: 'menu.refrigerators', image: '/images/menu/refrigerators.webp', description: 'menuDescription.refrigerators', items: [{ key: 'menu.refrigerators', category: 'Cooling Appliances' }] },
      { title: 'menu.freezers', image: '/images/menu/freezers.webp', description: 'menuDescription.freezers', items: [
        { key: 'menu.freezers', category: 'Cooling Appliances' },
        { key: 'menu.chestFreezers', category: 'Cooling Appliances' },
      ] },
    ],
  },
  {
    key: 'airConditioners', category: 'Air Conditioners', groups: [
      { title: 'menu.splitAc', image: '/images/menu/split-air-conditioners.webp', description: 'menuDescription.splitAc', items: [{ key: 'menu.splitAc', category: 'Air Conditioners' }] },
      { title: 'menu.inverterAc', image: '/images/menu/inverter-air-conditioners.webp', description: 'menuDescription.inverterAc', items: [{ key: 'menu.inverterAc', category: 'Air Conditioners' }] },
      { title: 'menu.windowAc', image: '/images/menu/window-air-conditioners.webp', description: 'menuDescription.windowAc', items: [{ key: 'menu.windowAc', category: 'Air Conditioners' }] },
      { title: 'menu.portableAc', image: '/images/menu/portable-air-conditioners.webp', description: 'menuDescription.portableAc', items: [{ key: 'menu.portableAc', category: 'Air Conditioners' }] },
    ],
  },
  {
    key: 'washingMachines', category: 'Washing Machines', groups: [
      { title: 'menu.frontLoad', image: '/images/menu/front-load-washers.webp', description: 'menuDescription.frontLoad', items: [{ key: 'menu.frontLoad', category: 'Washing Machines' }] },
      { title: 'menu.topLoad', image: '/images/menu/top-load-washers.webp', description: 'menuDescription.topLoad', items: [{ key: 'menu.topLoad', category: 'Washing Machines' }] },
      { title: 'menu.dishwashers', image: '/images/menu/dishwashers.webp', description: 'menuDescription.dishwashers', items: [{ key: 'menu.dishwashers', category: 'Washing Machines' }] },
    ],
  },
]

